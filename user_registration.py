"""
User registration module with face dataset collection
"""
import cv2
import os
import pickle
import numpy as np
from datetime import datetime
from typing import Tuple
import config
from face_recognition_module import FaceRecognitionSystem
from database import DatabaseManager
import sys


class UserRegistration:
    """Handle user registration and face dataset creation"""
    
    def __init__(self):
        self.db = DatabaseManager()
        self.face_system = FaceRecognitionSystem()
    
    def capture_face_samples(self, user_id: str, num_samples: int = 5) -> bool:
        """Capture multiple face samples for better recognition accuracy"""
        cap = None
        try:
            print("Initializing camera...")
            use_dshow = getattr(config, "USE_DSHOW_WINDOWS", True) and sys.platform == "win32"
            if use_dshow:
                print("Trying CAP_DSHOW backend...")
                cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
            else:
                print("Trying default backend...")
                cap = cv2.VideoCapture(config.CAMERA_INDEX)

            if not cap.isOpened():
                print("Failed to open camera with default index. Trying alternative indices...")
                for i in range(1, 5):
                    if use_dshow:
                        print(f"Trying CAP_DSHOW backend with index {i}...")
                        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
                    else:
                        print(f"Trying default backend with index {i}...")
                        cap = cv2.VideoCapture(i)
                    if cap.isOpened():
                        print(f"Camera opened successfully with index {i}.")
                        break

                if not cap.isOpened():
                    print("Error: Camera not available. Check cable, permissions, or other apps using the camera.")
                    return False

            print("Camera initialized successfully.")
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce latency
        except Exception as e:
            print(f"Camera initialization error: {str(e)}")
            return False
        
        samples_dir = os.path.join(config.FACE_IMAGES_DIR, user_id)
        os.makedirs(samples_dir, exist_ok=True)
        
        samples_captured = 0
        print(f"Capturing {num_samples} face samples for {user_id}")
        print("Press SPACE to capture, ESC to cancel")
        
        while samples_captured < num_samples:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Detect faces
            face_locations, rgb_frame = self.face_system.detect_faces(frame)
            
            # Draw rectangle on detected face
            if face_locations:
                top, right, bottom, left = face_locations[0]
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                cv2.putText(
                    frame, 
                    f"Sample {samples_captured + 1}/{num_samples} - Press SPACE", 
                    (10, 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 
                    0.7, 
                    (0, 255, 0), 
                    2
                )
            else:
                cv2.putText(
                    frame, 
                    "No face detected", 
                    (10, 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 
                    0.7, 
                    (0, 0, 255), 
                    2
                )
            
            cv2.imshow("Face Registration", frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):  # Space to capture
                if face_locations:
                    # Save the sample
                    sample_path = os.path.join(
                        samples_dir, 
                        f"sample_{samples_captured + 1}.jpg"
                    )
                    cv2.imwrite(sample_path, frame)
                    samples_captured += 1
                    print(f"Sample {samples_captured} captured")
            elif key == 27:  # ESC to cancel
                cap.release()
                cv2.destroyAllWindows()
                return False
        
        cap.release()
        cv2.destroyAllWindows()
        return samples_captured == num_samples
    
    def create_face_encoding(self, user_id: str) -> bool:
        """Create face encoding from captured samples"""
        samples_dir = os.path.join(config.FACE_IMAGES_DIR, user_id)
        
        if not os.path.exists(samples_dir):
            return False
        
        # Get all sample images
        sample_files = [
            f for f in os.listdir(samples_dir) 
            if f.endswith(('.jpg', '.jpeg', '.png'))
        ]
        
        if not sample_files:
            return False
        
        # Encode all samples and average them for better accuracy
        encodings = []
        for sample_file in sample_files:
            sample_path = os.path.join(samples_dir, sample_file)
            encoding = self.face_system.encode_face(sample_path)
            if encoding is not None:
                encodings.append(encoding)
        
        if not encodings:
            return False
        
        # Average the encodings
        avg_encoding = np.mean(encodings, axis=0)
        
        # Save the encoding
        encoding_path = os.path.join(
            config.FACE_ENCODINGS_DIR, 
            f"{user_id}.pkl"
        )
        with open(encoding_path, 'wb') as f:
            pickle.dump(avg_encoding, f)
        
        return True
    
    def register_user(
        self, 
        user_id: str, 
        name: str, 
        email: str = None, 
        phone: str = None, 
        department: str = None,
        num_samples: int = 5
    ) -> Tuple[bool, str]:
        """Complete user registration process"""
        # Check if user already exists
        existing_user = self.db.get_user(user_id)
        if existing_user:
            return False, f"User ID {user_id} already exists"
        
        # Capture face samples
        if not self.capture_face_samples(user_id, num_samples):
            return False, "Failed to capture face samples"
        
        # Create face encoding
        if not self.create_face_encoding(user_id):
            return False, "Failed to create face encoding"
        
        # Save encoding path
        encoding_path = os.path.join(
            config.FACE_ENCODINGS_DIR, 
            f"{user_id}.pkl"
        )
        
        # Add user to database
        success, message = self.db.add_user(
            user_id=user_id,
            name=name,
            email=email,
            phone=phone,
            department=department,
            face_encoding_path=encoding_path
        )
        
        if success:
            # Reload known faces
            self.face_system.load_known_faces()
            return True, "User registered successfully"
        else:
            return False, message
    
    def close(self):
        """Close database connection"""
        self.db.close()

