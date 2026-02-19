from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, flash, session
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
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize modules
face_system = FaceRecognitionSystem()
attendance_manager = AttendanceManager()
registration = UserRegistration()
report_manager = ReportManager()

# Global variables for camera
camera_active = False
recognition_active = False
camera_thread = None
current_frame = None

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/attendance')
def attendance():
    """Live attendance page"""
    return render_template('attendance.html')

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

@app.route('/camera_test')
def camera_test():
    """Camera test page"""
    return render_template('camera_test.html')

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
        return jsonify({'status': 'success', 'message': 'Camera started'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/stop_camera')
def stop_camera():
    """Stop camera feed"""
    global camera_active, recognition_active
    camera_active = False
    recognition_active = False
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
        socketio.emit('status_update', {'message': 'Recognition started', 'type': 'success'})
        return jsonify({'status': 'success', 'message': 'Recognition started'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/stop_recognition')
def stop_recognition():
    """Stop face recognition"""
    global recognition_active
    recognition_active = False
    socketio.emit('status_update', {'message': 'Recognition stopped', 'type': 'info'})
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
            socketio.emit('user_deleted', {'user_id': user_id})
        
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
    emit('status_update', {'message': 'Connected to server', 'type': 'info'})

def camera_loop():
    """Camera capture and processing loop"""
    global camera_active, recognition_active, current_frame
    
    print("Starting camera loop...")
    
    # Try DSHOW backend first on Windows, then fallback to default
    import sys
    use_dshow = getattr(config, "USE_DSHOW_WINDOWS", True) and sys.platform == "win32"
    
    print(f"Camera index: {config.CAMERA_INDEX}")
    print(f"Using DSHOW: {use_dshow}")
    
    # Test camera access first
    test_cap = cv2.VideoCapture(config.CAMERA_INDEX)
    if use_dshow:
        test_cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
    
    if not test_cap.isOpened():
        error_msg = f"Failed to open camera {config.CAMERA_INDEX}"
        print(error_msg)
        socketio.emit('camera_error', {'message': error_msg})
        return
    
    # Test if we can read frames
    ret, test_frame = test_cap.read()
    if not ret or test_frame is None:
        error_msg = "Camera opened but cannot read frames"
        print(error_msg)
        socketio.emit('camera_error', {'message': error_msg})
        test_cap.release()
        return
    
    print(f"Camera test successful. Frame size: {test_frame.shape}")
    test_cap.release()
    
    # Now start the actual camera loop
    if use_dshow:
        cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(config.CAMERA_INDEX)
    else:
        cap = cv2.VideoCapture(config.CAMERA_INDEX)
    
    if not cap.isOpened():
        socketio.emit('camera_error', {'message': 'Failed to open camera'})
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, config.FRAME_RATE)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    socketio.emit('status_update', {'message': 'Camera initialized successfully', 'type': 'success'})
    
    frame_count = 0
    no_frame_count = 0
    
    while camera_active:
        ret, frame = cap.read()
        if not ret or frame is None:
            no_frame_count += 1
            print(f"No frame received (count: {no_frame_count})")
            if no_frame_count > 10:
                socketio.emit('camera_error', {'message': 'Camera not providing frames. Check camera connection.'})
                break
            continue
        else:
            no_frame_count = 0
        
        current_frame = frame.copy()
        frame_count += 1
        
        # Always emit frames when camera is active
        if frame_count % 2 == 0:
            try:
                # Process recognition if active
                if recognition_active:
                    results = face_system.process_frame(frame)
                else:
                    results = []
                
                # Draw results on frame
                display_frame = frame.copy()
                if recognition_active:
                    display_frame = face_system.draw_results(display_frame, results, show_landmarks=getattr(config, 'SHOW_FACE_LANDMARKS', True))
                
                # Convert frame to base64 for web display
                success, buffer = cv2.imencode('.jpg', display_frame)
                if success:
                    frame_data = base64.b64encode(buffer).decode('utf-8')
                    
                    # Emit frame to all connected clients
                    socketio.emit('camera_frame', {'frame': frame_data, 'results': results})
                    
                    if frame_count % 30 == 0:
                        print(f"Successfully emitted frame {frame_count}")
                else:
                    print("Failed to encode frame")
                    
            except Exception as e:
                print("Error processing frame:", str(e))
        
        time.sleep(0.033)
    
    cap.release()
    print("Camera loop ended")

if __name__ == '__main__':
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    socketio.run(app, debug=True, host='0.0.0.0', port=8080)
