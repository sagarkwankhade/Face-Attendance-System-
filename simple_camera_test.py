from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import cv2
import base64
import time
import threading
import os

app = Flask(__name__)
app.secret_key = 'test-key'
socketio = SocketIO(app, cors_allowed_origins="*")

camera_active = False
cap = None

@app.route('/')
def index():
    # Create a simple HTML template inline to avoid template issues
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Simple Camera Test</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body>
        <div class="container mt-4">
            <div class="card">
                <div class="card-body">
                    <h4>Simple Camera Test (Port 8081)</h4>
                    
                    <div class="mb-3">
                        <button id="start-camera" class="btn btn-primary">Start Camera</button>
                        <button id="stop-camera" class="btn btn-danger">Stop Camera</button>
                    </div>
                    
                    <div id="camera-feed" style="width: 640px; height: 480px; border: 1px solid #ccc; background: #000;">
                        <p style="color: white; text-align: center; padding-top: 200px;">Camera feed will appear here</p>
                    </div>
                    
                    <div id="status" class="mt-3 alert alert-info">Click Start Camera to begin</div>
                </div>
            </div>
        </div>

        <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.7.2/socket.io.js"></script>
        <script>
            const socket = io();
            
            document.getElementById('start-camera').onclick = async () => {
                const response = await fetch('/api/start_simple_camera');
                const data = await response.json();
                document.getElementById('status').innerHTML = data.message;
                document.getElementById('status').className = 'alert alert-' + (data.status === 'success' ? 'success' : 'danger');
            };
            
            document.getElementById('stop-camera').onclick = async () => {
                const response = await fetch('/api/stop_simple_camera');
                const data = await response.json();
                document.getElementById('status').innerHTML = data.message;
                document.getElementById('status').className = 'alert alert-' + (data.status === 'success' ? 'success' : 'danger');
            };
            
            socket.on('camera_frame', function(data) {
                const img = document.createElement('img');
                img.src = 'data:image/jpeg;base64,' + data.frame;
                img.style.width = '640px';
                img.style.height = '480px';
                
                const container = document.getElementById('camera-feed');
                container.innerHTML = '';
                container.appendChild(img);
                
                document.getElementById('status').innerHTML = 'Receiving camera frames...';
                document.getElementById('status').className = 'alert alert-success';
            });
            
            socket.on('camera_error', function(data) {
                document.getElementById('status').innerHTML = 'Error: ' + data.message;
                document.getElementById('status').className = 'alert alert-danger';
            });
            
            socket.on('status_update', function(data) {
                document.getElementById('status').innerHTML = data.message;
                document.getElementById('status').className = 'alert alert-' + (data.type || 'info');
            });
        </script>
    </body>
    </html>
    '''

@app.route('/simple_camera')
def simple_camera():
    return render_template('camera_test.html')

@app.route('/api/start_simple_camera')
def start_simple_camera():
    global camera_active, cap
    try:
        if not camera_active:
            camera_active = True
            threading.Thread(target=simple_camera_loop, daemon=True).start()
        return jsonify({'status': 'success', 'message': 'Simple camera started'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/stop_simple_camera')
def stop_simple_camera():
    global camera_active, cap
    camera_active = False
    if cap:
        cap.release()
        cap = None
    return jsonify({'status': 'success', 'message': 'Simple camera stopped'})

def simple_camera_loop():
    global camera_active, cap
    print("Starting simple camera loop...")
    
    # Try different camera indices
    for i in range(3):
        print(f"Trying camera index {i}")
        test_cap = cv2.VideoCapture(i)
        if test_cap.isOpened():
            ret, frame = test_cap.read()
            if ret and frame is not None:
                print(f"Camera {i} works! Frame size: {frame.shape}")
                cap = test_cap
                break
            test_cap.release()
        else:
            print(f"Camera {i} failed to open")
    
    if not cap or not cap.isOpened():
        emit('camera_error', {'message': 'No working camera found'})
        return
    
    emit('status_update', {'message': f'Camera started with index {cap.get(cv2.CAP_PROP_FRAME_WIDTH)}', 'type': 'success'})
    
    frame_count = 0
    while camera_active:
        ret, frame = cap.read()
        if not ret or frame is None:
            print("No frame received")
            continue
        
        frame_count += 1
        
        # Just emit the raw frame every 10 frames
        if frame_count % 10 == 0:
            try:
                _, buffer = cv2.imencode('.jpg', frame)
                frame_data = base64.b64encode(buffer).decode('utf-8')
                emit('camera_frame', {'frame': frame_data, 'results': []})
                print(f"Emitted frame {frame_count}")
            except Exception as e:
                print(f"Error encoding frame: {e}")
        
        time.sleep(0.1)

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=8082)
