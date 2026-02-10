"""
Configuration file for Face Recognition Attendance System
"""
import os

# Database configuration
DATABASE_NAME = "attendance_system.db"

# Face recognition settings
FACE_ENCODINGS_DIR = "face_encodings"
FACE_IMAGES_DIR = "face_images"
# Lower tolerance = stricter matching (helps avoid wrong-person matches)
TOLERANCE = 0.5  # was 0.6
NUM_JITTERS = 1  # Number of times to re-sample the face when calculating encoding
MODEL = "hog"  # "hog" (faster, less accurate) or "cnn" (slower, more accurate)

# Camera settings
CAMERA_INDEX = 0  # Try 0, 1, 2 if default does not work
# 480p resolution for lighter processing
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
# Target frame rate for smoother camera feed
FRAME_RATE = 30  # 30 FPS
# Use DirectShow on Windows for more reliable camera (set to False to use default)
USE_DSHOW_WINDOWS = True

# Attendance settings
ATTENDANCE_WINDOW_MINUTES = 5  # Time window to prevent duplicate attendance
# Threshold for marking attendance (0.0–1.0)
MIN_FACE_DETECTION_CONFIDENCE = 0.7  # higher = stricter

# Performance tuning
# Run full face recognition only every N frames (smaller = more CPU, larger = less lag)
RECOGNITION_FRAME_SKIP = 4  # process every 4th frame to reduce lag

# Detect faces at distance: 1 = better for far/small faces, 0 = fastest but misses distant faces
FACE_UPSAMPLE_TIMES = 1  # 1 helps detect when you're farther from camera

# Run detection on smaller frame for speed (0.5 = half size), then scale results back
DETECTION_SCALE = 0.5  # smaller = faster, larger = better for very small faces

# Face landmark settings
SHOW_FACE_LANDMARKS = True  # Show 68-point face mesh on detected faces
LANDMARK_COLOR = (0, 255, 255)  # Yellow color for landmarks (BGR format)
LANDMARK_THICKNESS = 1  # Thickness of landmark lines

# Create necessary directories
os.makedirs(FACE_ENCODINGS_DIR, exist_ok=True)
os.makedirs(FACE_IMAGES_DIR, exist_ok=True)

