# Web Application Entry Point
# Run this file to start the web application

import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, socketio

if __name__ == '__main__':
    print("Starting Face Recognition Attendance System Web Application...")
    print("Access the application at: http://localhost:8080")  
    print("Press Ctrl+C to stop the server")
    
    # Run the Flask application with SocketIO on port 8080
    socketio.run(app, debug=True, host='0.0.0.0', port=8080)
