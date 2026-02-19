from flask import Flask, render_template, request, jsonify, send_file
from flask_socketio import SocketIO, emit
import cv2
import numpy as np
import base64
import json
from datetime import datetime, date
import threading
import time
from database import DatabaseManager
from face_recognition_module import FaceRecognitionSystem
from attendance import AttendanceManager
from user_registration import UserRegistration
from reports import ReportManager
import config
import os
from werkzeug.utils import secure_filename
import io
import pandas as pd

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Initialize modules
face_system = FaceRecognitionSystem()
attendance_manager = AttendanceManager()
registration = UserRegistration()
report_manager = ReportManager()

# Global variables for camera
camera_active = False
recognition_active = False
current_frame = None
camera_thread = None

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/attendance')
def attendance():
    """Live attendance page"""
    return render_template('attendance_fixed.html')

@app.route('/register')
def register():
    """User registration page"""
    return render_template('register.html')

@app.route('/view_attendance')
def view_attendance():
    """View attendance records page"""
    return render_template('view_attendance.html')

@app.route('/users')
def users():
    """User management page"""
    return render_template('users.html')

@app.route('/reports')
def reports():
    """Reports page"""
    return render_template('reports.html')

@app.route('/api/start_camera')
def start_camera():
    """Start camera feed"""
    global camera_active, camera_thread
    try:
        if not camera_active:
            camera_active = True
            camera_thread = threading.Thread(target=camera_loop, daemon=True)
            camera_thread.start()
            print("Camera thread started")
        return jsonify({'status': 'success', 'message': 'Camera started'})
    except Exception as e:
        print(f"Error starting camera: {e}")
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/stop_camera')
def stop_camera():
    """Stop camera feed"""
    global camera_active, recognition_active
    camera_active = False
    recognition_active = False
    print("Camera stopped via API")
    return jsonify({'status': 'success', 'message': 'Camera stopped'})

@app.route('/api/start_recognition')
def start_recognition():
    """Start face recognition"""
    global recognition_active
    try:
        # Check if there are registered users
        db = DatabaseManager()
        users = db.get_all_users()
        db.close()
        
        if len(users) == 0:
            return jsonify({'status': 'error', 'message': 'No users registered'})
        
        recognition_active = True
        print("Recognition started")
        return jsonify({'status': 'success', 'message': 'Recognition started'})
    except Exception as e:
        print(f"Error starting recognition: {e}")
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/stop_recognition')
def stop_recognition():
    """Stop face recognition"""
    global recognition_active
    recognition_active = False
    print("Recognition stopped")
    return jsonify({'status': 'success', 'message': 'Recognition stopped'})

@app.route('/api/get_attendance')
def get_attendance():
    """Get attendance records"""
    try:
        db = DatabaseManager()
        user_id = request.args.get('user_id')
        date_str = request.args.get('date')
        subject = request.args.get('subject', 'All')
        
        records = []
        
        if subject != "All":
            if date_str:
                try:
                    filter_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                    records = db.get_attendance_by_subject(subject, filter_date, filter_date)
                except:
                    records = db.get_attendance_by_subject(subject)
            else:
                records = db.get_attendance_by_subject(subject)
            
            if user_id:
                records = [r for r in records if r.user_id == user_id]
        else:
            if user_id:
                user = db.get_user(user_id)
                if user:
                    records = db.get_attendance_by_user(user_id)
                else:
                    records = []
            else:
                if date_str:
                    try:
                        filter_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                        records = db.get_attendance_by_date(filter_date)
                    except:
                        records = db.get_all_attendance()
                else:
                    records = db.get_all_attendance()
        
        attendance_data = []
        for record in records:
            attendance_data.append({
                'id': record.id,
                'user_id': record.user_id,
                'name': record.name,
                'date': record.date.strftime("%Y-%m-%d"),
                'time': record.date.strftime("%H:%M:%S"),
                'subject': record.subject or "N/A",
                'confidence': f"{record.confidence:.2f}" if record.confidence else "N/A",
                'status': record.status
            })
        
        db.close()
        return jsonify({'status': 'success', 'data': attendance_data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/get_users')
def get_users():
    """Get all users"""
    try:
        db = DatabaseManager()
        users = db.get_all_users()
        user_data = []
        for user in users:
            user_data.append({
                'user_id': user.user_id,
                'name': user.name,
                'email': user.email or "",
                'department': user.department or "",
                'registered_date': user.registered_date.strftime("%Y-%m-%d %H:%M:%S")
            })
        db.close()
        return jsonify({'status': 'success', 'data': user_data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/delete_user/<user_id>')
def delete_user(user_id):
    """Delete a user"""
    try:
        db = DatabaseManager()
        success = db.delete_user(user_id)
        db.close()
        
        if success:
            face_system.load_known_faces()
        
        return jsonify({'status': 'success' if success else 'error', 
                       'message': 'User deleted successfully' if success else 'Failed to delete user'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/get_summary')
def get_summary():
    """Get today's attendance summary"""
    try:
        records = attendance_manager.get_today_attendance()
        total = len(records)
        present = len([r for r in records if r.status == 'Present'])
        return jsonify({
            'status': 'success',
            'data': {
                'total': total,
                'present': present,
                'absent': total - present
            }
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print("Client connected")

def camera_loop():
    """Camera capture and processing loop"""
    global camera_active, recognition_active, current_frame
    
    print("Starting camera loop...")
    print(f"Camera index: {config.CAMERA_INDEX}")
    
    # Simple camera initialization
    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    
    if not cap.isOpened():
        print("ERROR: Could not open camera")
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, config.FRAME_RATE)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    print(f"Camera initialized: {config.FRAME_WIDTH}x{config.FRAME_HEIGHT}")
    print(f"Camera is opened: {cap.isOpened()}")
    
    frame_count = 0
    no_frame_count = 0
    loop_count = 0
    
    while camera_active:
        loop_count += 1
        print(f"Camera loop iteration {loop_count}, camera_active: {camera_active}")
        
        ret, frame = cap.read()
        if not ret or frame is None:
            no_frame_count += 1
            print(f"No frame received (count: {no_frame_count})")
            if no_frame_count > 10:
                print("Camera not providing frames, stopping...")
                break
            continue
        else:
            no_frame_count = 0
        
        current_frame = frame.copy()
        frame_count += 1
        
        # Emit frames every 3 frames for better performance
        if frame_count % 3 == 0:
            try:
                print("Processing frame for emission...")
                # Process recognition if active
                if recognition_active:
                    print("Face recognition is active, processing...")
                    results = face_system.process_frame(frame)
                else:
                    results = []
                    print("Face recognition is inactive")
                
                # Draw results on frame
                display_frame = frame.copy()
                if recognition_active:
                    display_frame = face_system.draw_results(display_frame, results, show_landmarks=getattr(config, 'SHOW_FACE_LANDMARKS', True))
                
                # Convert frame to base64 for web display
                success, buffer = cv2.imencode('.jpg', display_frame)
                if success:
                    frame_data = base64.b64encode(buffer).decode('utf-8')
                    print(f"Frame encoded successfully, size: {len(frame_data)}")
                    
                    # Store frame data for polling
                    with app.app_context():
                        socketio.emit('camera_frame', {'frame': frame_data, 'results': results})
                        print("Frame emitted via SocketIO")
                    
                    if frame_count % 30 == 0:
                        print(f"Successfully emitted frame {frame_count}")
                else:
                    print("Failed to encode frame")
                    
            except Exception as e:
                print(f"Error processing frame: {e}")
        
        time.sleep(0.033)
    
    print("Camera loop ended normally")

# Simple polling endpoint for camera frames
@app.route('/api/get_camera_frame')
def get_camera_frame():
    """Get latest camera frame for polling"""
    global current_frame
    if current_frame is not None:
        try:
            success, buffer = cv2.imencode('.jpg', current_frame)
            if success:
                frame_data = base64.b64encode(buffer).decode('utf-8')
                return jsonify({'status': 'success', 'frame': frame_data})
            else:
                return jsonify({'status': 'error', 'message': 'Failed to encode frame'})
        except Exception as e:
            return jsonify({'status': 'error', 'message': str(e)})
    else:
        return jsonify({'status': 'error', 'message': 'No camera frame available'})

if __name__ == '__main__':
    print("Starting Face Recognition Web Application...")
    print("Access at: http://localhost:8084")
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    # Use regular Flask development server
    app.run(debug=True, host='0.0.0.0', port=8084, threaded=True)
