import cv2
import base64
import time

print("Testing camera directly...")

# Test camera access
for i in range(3):
    print(f"Testing camera index {i}")
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        ret, frame = cap.read()
        if ret and frame is not None:
            print(f"✅ Camera {i} works! Frame size: {frame.shape}")
            
            # Test frame encoding
            success, buffer = cv2.imencode('.jpg', frame)
            if success:
                frame_data = base64.b64encode(buffer).decode('utf-8')
                print(f"✅ Frame encoding works! Data size: {len(frame_data)}")
            else:
                print("❌ Frame encoding failed")
            
            cap.release()
            break
        else:
            print(f"❌ Camera {i} failed to read frames")
        cap.release()

print("Camera test completed.")
