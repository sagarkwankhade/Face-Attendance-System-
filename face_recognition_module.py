"""
Face detection and recognition module using OpenCV and face_recognition
"""
import cv2
import face_recognition
import numpy as np
import pickle
import os
import config
import dlib
from typing import List, Tuple, Optional


class FaceRecognitionSystem:
    """Face recognition system for detection and identification"""
    
    def __init__(self):
        self.known_face_encodings = []
        self.known_face_ids = []
        self.known_face_names = []
        
        # Initialize dlib face detector and shape predictor for landmarks
        self.detector = dlib.get_frontal_face_detector()
        # Try to load shape predictor file (commonly available with dlib)
        try:
            self.predictor = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")
        except:
            # If file doesn't exist, create a simple fallback
            print("Warning: shape_predictor_68_face_landmarks.dat not found. Landmarks will be approximated.")
            self.predictor = None
        
        self.load_known_faces()
    
    def load_known_faces(self):
        """Load all known face encodings from the database and files"""
        from database import DatabaseManager
        
        db = DatabaseManager()
        users = db.get_all_users()
        db.close()
        
        self.known_face_encodings = []
        self.known_face_ids = []
        self.known_face_names = []
        
        for user in users:
            if user.face_encoding_path and os.path.exists(user.face_encoding_path):
                try:
                    with open(user.face_encoding_path, 'rb') as f:
                        encoding = pickle.load(f)
                    self.known_face_encodings.append(encoding)
                    self.known_face_ids.append(user.user_id)
                    self.known_face_names.append(user.name)
                except Exception as e:
                    print(f"Error loading encoding for {user.user_id}: {e}")
    
    def detect_faces(self, frame):
        """Detect faces in a frame"""
        # Convert BGR to RGB (face_recognition uses RGB)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Find face locations
        face_locations = face_recognition.face_locations(
            rgb_frame,
            number_of_times_to_upsample=getattr(config, "FACE_UPSAMPLE_TIMES", 0),
            model=config.MODEL
        )
        
        return face_locations, rgb_frame
    
    def encode_face(self, image_path: str) -> Optional[np.ndarray]:
        """Encode a face from an image file"""
        try:
            image = face_recognition.load_image_file(image_path)
            encodings = face_recognition.face_encodings(
                image, 
                num_jitters=config.NUM_JITTERS
            )
            if encodings:
                return encodings[0]
        except Exception as e:
            print(f"Error encoding face from {image_path}: {e}")
        return None
    
    def encode_face_from_frame(self, frame, face_location=None):
        """Encode a face from a frame"""
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            if face_location:
                encodings = face_recognition.face_encodings(
                    rgb_frame, 
                    [face_location],
                    num_jitters=config.NUM_JITTERS
                )
            else:
                encodings = face_recognition.face_encodings(
                    rgb_frame,
                    num_jitters=config.NUM_JITTERS
                )
            if encodings:
                return encodings[0]
        except Exception as e:
            print(f"Error encoding face from frame: {e}")
        return None
    
    def recognize_face(self, face_encoding) -> Tuple[Optional[str], Optional[str], float]:
        """Recognize a face encoding against known faces"""
        if len(self.known_face_encodings) == 0:
            return None, None, 0.0
        
        # Calculate face distances
        face_distances = face_recognition.face_distance(
            self.known_face_encodings, 
            face_encoding
        )
        
        # Find the best match
        best_match_index = np.argmin(face_distances)
        best_distance = face_distances[best_match_index]
        confidence = 1.0 - best_distance  # Convert distance (0–1) to confidence (1–0)

        # If below system confidence threshold or above tolerance, treat as unknown
        if best_distance <= config.TOLERANCE and confidence >= getattr(
            config, "MIN_FACE_DETECTION_CONFIDENCE", 0.7
        ):
            user_id = self.known_face_ids[best_match_index]
            name = self.known_face_names[best_match_index]
            return user_id, name, confidence

        # Not confident enough – return as unknown but keep confidence for debugging
        return None, None, confidence
    
    def process_frame(self, frame) -> List[Tuple]:
        """Process a frame and return detected faces with recognition results"""
        face_locations, rgb_frame = self.detect_faces(frame)
        results = []
        
        for face_location in face_locations:
            # Encode the face
            face_encoding = face_recognition.face_encodings(
                rgb_frame, 
                [face_location],
                num_jitters=config.NUM_JITTERS
            )
            
            if face_encoding:
                # Recognize the face
                user_id, name, confidence = self.recognize_face(face_encoding[0])
                results.append({
                    'location': face_location,
                    'user_id': user_id,
                    'name': name,
                    'confidence': confidence
                })
            else:
                results.append({
                    'location': face_location,
                    'user_id': None,
                    'name': None,
                    'confidence': 0.0
                })
        
        return results
    
    def get_face_landmarks(self, frame, face_location):
        """Get 68-point facial landmarks for a face location"""
        try:
            # Convert face_location format to dlib rectangle
            top, right, bottom, left = face_location
            dlib_rect = dlib.rectangle(left, top, right, bottom)
            
            if self.predictor:
                # Use dlib shape predictor for accurate landmarks
                landmarks = self.predictor(frame, dlib_rect)
                points = [(landmarks.part(i).x, landmarks.part(i).y) for i in range(68)]
                return points
            else:
                # Fallback: use face_recognition landmarks (less accurate but works)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                face_landmarks_list = face_recognition.face_landmarks(rgb_frame, [face_location])
                if face_landmarks_list:
                    # Convert face_recognition landmarks to 68-point format
                    landmarks_dict = face_landmarks_list[0]
                    points = []
                    # Map face_recognition landmarks to approximate 68-point format
                    mapping = {
                        'chin': list(range(0, 17)),      # 0-16
                        'left_eyebrow': list(range(17, 22)),  # 17-21
                        'right_eyebrow': list(range(22, 27)), # 22-26
                        'nose_bridge': list(range(27, 31)),   # 27-30
                        'nose_tip': list(range(31, 36)),      # 31-35
                        'left_eye': list(range(36, 42)),      # 36-41
                        'right_eye': list(range(42, 48)),     # 42-47
                        'top_lip': list(range(48, 55)),       # 48-54
                        'bottom_lip': list(range(55, 68))     # 55-67
                    }
                    
                    for feature, indices in mapping.items():
                        if feature in landmarks_dict:
                            feature_points = landmarks_dict[feature]
                            for i, point in enumerate(feature_points):
                                if len(points) <= max(indices):
                                    points.append(point)
                    
                    # Ensure we have exactly 68 points (pad with zeros if needed)
                    while len(points) < 68:
                        points.append((0, 0))
                    return points[:68]
                else:
                    return None
        except Exception as e:
            print(f"Error detecting landmarks: {e}")
            return None
    
    def draw_face_mesh(self, frame, landmarks, color=(0, 255, 0), thickness=1):
        """Draw mesh pattern connecting facial landmarks"""
        if landmarks is None or len(landmarks) != 68:
            return frame
        
        # Define connections for 68-point mesh pattern
        connections = [
            # Jaw line
            (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 9), (9, 10), (10, 11), (11, 12), (12, 13), (13, 14), (14, 15), (15, 16),
            # Right eyebrow
            (17, 18), (18, 19), (19, 20), (20, 21),
            # Left eyebrow
            (22, 23), (23, 24), (24, 25), (25, 26),
            # Nose bridge
            (27, 28), (28, 29), (29, 30),
            # Nose bottom
            (30, 31), (31, 32), (32, 33), (33, 34), (34, 35),
            # Right eye
            (36, 37), (37, 38), (38, 39), (39, 40), (40, 41), (41, 36),
            # Left eye
            (42, 43), (43, 44), (44, 45), (45, 46), (46, 47), (47, 42),
            # Outer lip
            (48, 49), (49, 50), (50, 51), (51, 52), (52, 53), (53, 54), (54, 55), (55, 56), (56, 57), (57, 58), (58, 59), (59, 48),
            # Inner lip
            (60, 61), (61, 62), (62, 63), (63, 64), (64, 65), (65, 66), (66, 67), (67, 60),
            # Additional mesh connections for more detailed pattern
            # Connect nose to eyes
            (27, 36), (27, 42), (30, 36), (30, 42),
            # Connect eyebrows to eyes
            (17, 36), (21, 39), (22, 42), (26, 45),
            # Connect nose bridge to eyebrows
            (27, 19), (27, 24),
            # Connect jaw to chin
            (0, 36), (16, 45)
        ]
        
        # Draw connections
        for start, end in connections:
            if start < len(landmarks) and end < len(landmarks):
                pt1 = (int(landmarks[start][0]), int(landmarks[start][1]))
                pt2 = (int(landmarks[end][0]), int(landmarks[end][1]))
                cv2.line(frame, pt1, pt2, color, thickness)
        
        # Draw landmark points
        for point in landmarks:
            cv2.circle(frame, (int(point[0]), int(point[1])), 1, color, -1)
        
        return frame
    
    def draw_results(self, frame, results, show_landmarks=True):
        """Draw bounding boxes, labels, and face mesh on the frame"""
        for result in results:
            top, right, bottom, left = result['location']
            
            # Draw rectangle
            color = (0, 255, 0) if result['user_id'] else (0, 0, 255)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            
            # Draw face mesh if enabled
            if show_landmarks and getattr(config, 'SHOW_FACE_LANDMARKS', True):
                landmarks = self.get_face_landmarks(frame, result['location'])
                if landmarks:
                    mesh_color = (0, 255, 255) if result['user_id'] else (255, 0, 255)
                    frame = self.draw_face_mesh(frame, landmarks, color=mesh_color, thickness=1)
            
            # Draw label
            if result['user_id']:
                label = f"{result['name']} ({result['confidence']:.2f})"
            else:
                label = "Unknown"
            
            # Draw label background
            cv2.rectangle(
                frame, 
                (left, bottom - 35), 
                (right, bottom), 
                color, 
                cv2.FILLED
            )
            
            # Draw label text
            cv2.putText(
                frame, 
                label, 
                (left + 6, bottom - 6), 
                cv2.FONT_HERSHEY_DUPLEX, 
                0.6, 
                (255, 255, 255), 
                1
            )
        
        return frame

