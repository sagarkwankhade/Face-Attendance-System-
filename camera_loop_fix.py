"""
Camera capture and processing loop"""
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
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce latency
    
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
        
        # Always emit frames when camera is active, regardless of recognition state
        if frame_count % 2 == 0:  # Emit every 2nd frame for smoother feed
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
                                    subject = "Cognitive Technology"  # Default subject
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
                    socketio.emit('status_update', {'message': f'Error: {str(e)}', 'type': 'error'})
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
                
                if frame_emission_count % 30 == 0:  # Log every 30 frames
                    print(f"Emitted {frame_emission_count} frames")
                
            except Exception as e:
                print(f"Error emitting frame: {e}")
        
        time.sleep(0.033)  # ~30 FPS
    
    cap.release()
    print("Camera loop ended")
