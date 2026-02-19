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

@app.route('/api/register_user', methods=['POST'])
def register_user():
    """Register a new user"""
    try:
        data = request.form
        user_id = data.get('user_id')
        name = data.get('name')
        email = data.get('email')
        phone = data.get('phone')
        department = data.get('department')
        num_samples = int(data.get('num_samples', 5))
        
        if not user_id or not name:
            return jsonify({'status': 'error', 'message': 'User ID and Name are required'})
        
        # Handle face image upload
        face_image = request.files.get('face_image')
        if face_image:
            filename = secure_filename(face_image.filename)
            image_path = os.path.join(config.FACE_IMAGES_DIR, f"{user_id}_{filename}")
            face_image.save(image_path)
        else:
            # Use camera capture method
            image_path = None
        
        success, message = registration.register_user(
            user_id, name, email, phone, department, num_samples, image_path
        )
        
        if success:
            face_system.load_known_faces()
            socketio.emit('user_registered', {'user_id': user_id, 'name': name})
        
        return jsonify({'status': 'success' if success else 'error', 'message': message})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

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

@app.route('/api/generate_report')
def generate_report():
    """Generate Excel report"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        user_id = request.args.get('user_id')
        subject = request.args.get('subject')
        
        # Generate report using existing report manager
        report_data = report_manager.generate_report(start_date, end_date, user_id, subject)
        
        # Create Excel file
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df = pd.DataFrame(report_data)
            df.to_excel(writer, index=False, sheet_name='Attendance Report')
        
        output.seek(0)
        filename = f"attendance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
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
    
    # Try DSHOW backend first on Windows, then fallback to default
    import sys
    use_dshow = getattr(config, "USE_DSHOW_WINDOWS", True) and sys.platform == "win32"
    
    print(f"Starting camera loop. DSHOW: {use_dshow}")
    
    if use_dshow:
        cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
        if not cap.isOpened():
            print("DSHOW backend failed, trying default...")
            cap = cv2.VideoCapture(config.CAMERA_INDEX)
    else:
        cap = cv2.VideoCapture(config.CAMERA_INDEX)
    
    if not cap.isOpened():
        print("ERROR: Could not open camera")
        socketio.emit('camera_error', {'message': 'Failed to open camera. Please check camera connection and permissions.'})
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, config.FRAME_RATE)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    print(f"Camera initialized successfully. Backend: {'DSHOW' if use_dshow else 'Default'}")
    socketio.emit('status_update', {'message': 'Camera initialized successfully', 'type': 'success'})
    
    last_recognized_time = {}
    consecutive_frames = {}
    frame_count = 0
    REQUIRED_CONSECUTIVE_FRAMES = 5
    FRAME_SKIP = getattr(config, "RECOGNITION_FRAME_SKIP", 4)
    last_results = []
    detection_scale = getattr(config, "DETECTION_SCALE", 0.5)
    
    frame_emission_count = 0
    
    while camera_active:
        ret, frame = cap.read()
        if not ret or frame is None:
            print("Warning: Blank frame received from camera")
            continue
        
        current_frame = frame.copy()
        frame_count += 1
        
        # Always emit frames when camera is active
        if frame_count % 2 == 0:
            try:
                # Process recognition every Nth frame
                if frame_count % FRAME_SKIP == 0 and recognition_active:
                    h, w = frame.shape[:2]
                    small_w = max(64, int(w * detection_scale))
                    small_h = max(48, int(h * detection_scale))
                    small_frame = cv2.resize(frame, (small_w, small_h))
                    results = face_system.process_frame(small_frame)
                    
                    # Scale face locations back
                    if detection_scale != 1.0 and results:
                        inv = 1.0 / detection_scale
                        scaled_results = []
                        for r in results:
                            t, rght, b, l = r['location']
                            scaled_results.append({
                                **r, 'location': (
                                    int(t * inv), int(rght * inv), int(b * inv), int(l * inv)
                                )
                            })
                        results = scaled_results
                    last_results = results
                    
                    # Process recognition results
                    for result in results:
                        if result['user_id']:
                            user_id = result['user_id']
                            name = result['name']
                            confidence = result.get('confidence', 0.0)
                            
                            # Track consecutive frames
                            if confidence >= config.MIN_FACE_DETECTION_CONFIDENCE:
                                consecutive_frames[user_id] = consecutive_frames.get(user_id, 0) + 1
                            else:
                                consecutive_frames[user_id] = 0
                            
                            # Mark attendance after stable frames
                            if consecutive_frames.get(user_id, 0) >= REQUIRED_CONSECUTIVE_FRAMES:
                                now = datetime.now()
                                last_time = last_recognized_time.get(user_id)
                                if last_time is None or (now - last_time).total_seconds() > 2:
                                    subject = "Cognitive Technology"
                                    success, message = attendance_manager.process_recognition_result(result, subject=subject)
                                    
                                    if success:
                                        socketio.emit('attendance_marked', {
                                            'user_id': user_id,
                                            'name': name,
                                            'confidence': confidence,
                                            'subject': subject
                                        })
                                        last_recognized_time[user_id] = now
                                        consecutive_frames[user_id] = 0
                                    else:
                                        socketio.emit('status_update', {'message': message, 'type': 'error'})
                except Exception as e:
                    print(f"Error in recognition processing: {e}")
                    socketio.emit('status_update', {'message': 'Error: ' + str(e), 'type': 'error'})
                else:
                    results = last_results
                
                # Draw results on frame
                display_frame = frame.copy()
                if recognition_active:
                    display_frame = face_system.draw_results(display_frame, results, show_landmarks=getattr(config, 'SHOW_FACE_LANDMARKS', True))
                
                # Convert frame to base64 for web display
                _, buffer = cv2.imencode('.jpg', display_frame)
                frame_data = base64.b64encode(buffer).decode('utf-8')
                
                # Emit frame to all connected clients
                socketio.emit('camera_frame', {'frame': frame_data, 'results': results})
                frame_emission_count += 1
                
                if frame_emission_count % 30 == 0:
                    print(f"Emitted {frame_emission_count} frames")
                
            except Exception as e:
                print(f"Error emitting frame: {e}")
        
        time.sleep(0.033)
    
    cap.release()
    print("Camera loop ended")

if __name__ == '__main__':
    # Create templates and static directories if they don't exist
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
