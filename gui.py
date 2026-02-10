"""
GUI module for Face Recognition Attendance System using Tkinter
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from datetime import datetime
import cv2
from PIL import Image, ImageTk
import threading
from database import DatabaseManager
from face_recognition_module import FaceRecognitionSystem
from attendance import AttendanceManager
from user_registration import UserRegistration
import config


class AttendanceGUI:
    """Main GUI application for the attendance system"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Face Recognition Attendance System")
        self.root.geometry("1200x700")
        
        # Initialize modules
        self.face_system = FaceRecognitionSystem()
        self.attendance_manager = AttendanceManager()
        self.registration = UserRegistration()
        
        # Camera
        self.cap = None
        self.is_camera_active = False
        self.current_frame = None
        
        # Create GUI
        self.create_widgets()
        
        # Defer camera start so GUI is fully ready (fixes "feed not starting" on some systems)
        self.root.after(500, self.start_camera)
    
    def create_widgets(self):
        """Create all GUI widgets"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Tab 1: Live Attendance
        self.attendance_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.attendance_frame, text="Live Attendance")
        self.create_attendance_tab()
        
        # Tab 2: User Registration
        self.registration_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.registration_frame, text="User Registration")
        self.create_registration_tab()
        
        # Tab 3: View Attendance
        self.view_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.view_frame, text="View Attendance")
        self.create_view_tab()
        
        # Tab 4: User Management
        self.users_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.users_frame, text="User Management")
        self.create_users_tab()
        
        # Tab 5: Reports
        self.reports_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.reports_frame, text="Reports")
        self.create_reports_tab()
    
    def create_attendance_tab(self):
        """Create live attendance tab"""
        # Left side - Camera feed
        left_frame = ttk.Frame(self.attendance_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        ttk.Label(left_frame, text="Camera Feed", font=("Arial", 12, "bold")).pack()
        self.video_label = ttk.Label(left_frame, text="Starting camera...")
        self.video_label.pack(padx=5, pady=5)
        
        # Control buttons
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(pady=5)
        
        # Subject selection
        subject_frame = ttk.Frame(left_frame)
        subject_frame.pack(pady=5, fill=tk.X)
        
        ttk.Label(subject_frame, text="Subject:").pack(side=tk.LEFT, padx=5)
        self.subject_var = tk.StringVar()
        self.subject_combo = ttk.Combobox(
            subject_frame,
            textvariable=self.subject_var,
            values=["Cognitive Technology", "Wireless Sensor Network", "Ethics In Data Science", "Data Modelling and Visualisation"],
            state="readonly",
            width=30
        )
        self.subject_combo.pack(side=tk.LEFT, padx=5)
        self.subject_combo.set("Cognitive Technology")  # Default selection
        
        # Landmark display toggle
        landmark_frame = ttk.Frame(left_frame)
        landmark_frame.pack(pady=5, fill=tk.X)
        
        self.show_landmarks_var = tk.BooleanVar(value=config.SHOW_FACE_LANDMARKS)
        self.landmark_checkbox = ttk.Checkbutton(
            landmark_frame,
            text="Show Face Landmarks (Mesh)",
            variable=self.show_landmarks_var,
            command=self.toggle_landmarks
        )
        self.landmark_checkbox.pack(side=tk.LEFT, padx=5)
        
        self.camera_btn = ttk.Button(
            button_frame,
            text="Start Camera",
            command=self.start_camera
        )
        self.camera_btn.pack(side=tk.LEFT, padx=5)
        
        self.start_btn = ttk.Button(
            button_frame, 
            text="Start Recognition", 
            command=self.start_recognition
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(
            button_frame, 
            text="Stop Recognition", 
            command=self.stop_recognition,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # Right side - Status and logs
        right_frame = ttk.Frame(self.attendance_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        ttk.Label(right_frame, text="Status", font=("Arial", 12, "bold")).pack()
        
        self.status_text = scrolledtext.ScrolledText(
            right_frame, 
            height=25, 
            width=40,
            wrap=tk.WORD
        )
        self.status_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Clear status button
        clear_btn_frame = ttk.Frame(right_frame)
        clear_btn_frame.pack(fill=tk.X, padx=5, pady=2)
        
        self.clear_status_btn = ttk.Button(
            clear_btn_frame,
            text="Clear Status & Start Fresh",
            command=self.clear_status_fresh
        )
        self.clear_status_btn.pack(side=tk.RIGHT, padx=5)
        
        # Today's attendance summary
        summary_frame = ttk.LabelFrame(right_frame, text="Today's Summary")
        summary_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.summary_label = ttk.Label(
            summary_frame, 
            text="Total: 0 | Present: 0",
            font=("Arial", 10)
        )
        self.summary_label.pack(pady=5)
        
        # Recognition status indicator
        self.status_indicator = ttk.Label(
            summary_frame,
            text="● Ready",
            font=("Arial", 9),
            foreground="gray"
        )
        self.status_indicator.pack(pady=2)
        
        self.update_summary()
    
    def create_registration_tab(self):
        """Create user registration tab"""
        main_frame = ttk.Frame(self.registration_frame)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Form fields
        fields = [
            ("Roll No:", "user_id"),  # Display label changed from User ID to Roll No
            ("Name:", "name"),
            ("Email:", "email"),
            ("Phone:", "phone"),
            ("Department:", "department"),
        ]
        
        self.reg_entries = {}
        for i, (label, field) in enumerate(fields):
            row_frame = ttk.Frame(main_frame)
            row_frame.pack(fill=tk.X, pady=5)
            
            ttk.Label(row_frame, text=label, width=15).pack(side=tk.LEFT)
            entry = ttk.Entry(row_frame, width=40)
            entry.pack(side=tk.LEFT, padx=5)
            self.reg_entries[field] = entry
        
        # Number of samples
        samples_frame = ttk.Frame(main_frame)
        samples_frame.pack(fill=tk.X, pady=5)
        ttk.Label(samples_frame, text="Face Samples:", width=15).pack(side=tk.LEFT)
        self.samples_var = tk.IntVar(value=5)
        samples_spin = ttk.Spinbox(
            samples_frame, 
            from_=3, 
            to=10, 
            textvariable=self.samples_var,
            width=10
        )
        samples_spin.pack(side=tk.LEFT, padx=5)
        
        # Register button
        ttk.Button(
            main_frame, 
            text="Register User", 
            command=self.register_user_action
        ).pack(pady=20)
        
        # Status label
        self.reg_status_label = ttk.Label(
            main_frame, 
            text="", 
            foreground="green"
        )
        self.reg_status_label.pack()
    
    def create_view_tab(self):
        """Create view attendance tab"""
        # Filters
        filter_frame = ttk.LabelFrame(self.view_frame, text="Filters")
        filter_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(filter_frame, text="User ID:").grid(row=0, column=0, padx=5, pady=5)
        self.filter_user_id = ttk.Entry(filter_frame, width=20)
        self.filter_user_id.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(filter_frame, text="Date:").grid(row=0, column=2, padx=5, pady=5)
        self.filter_date = ttk.Entry(filter_frame, width=20)
        self.filter_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.filter_date.grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Label(filter_frame, text="Subject:").grid(row=1, column=0, padx=5, pady=5)
        self.filter_subject_var = tk.StringVar()
        self.filter_subject_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.filter_subject_var,
            values=["All", "Cognitive Technology", "Wireless Sensor Network", "Ethics In Data Science", "Data Modelling and Visualisation"],
            state="readonly",
            width=18
        )
        self.filter_subject_combo.grid(row=1, column=1, padx=5, pady=5)
        self.filter_subject_combo.set("All")
        
        ttk.Button(
            filter_frame, 
            text="Filter", 
            command=self.filter_attendance
        ).grid(row=0, column=4, padx=5, pady=5)
        
        ttk.Button(
            filter_frame, 
            text="Show All", 
            command=self.show_all_attendance
        ).grid(row=0, column=5, padx=5, pady=5)
        
        # Attendance table
        table_frame = ttk.Frame(self.view_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Treeview for attendance records
        columns = ("ID", "User ID", "Name", "Date", "Time", "Subject", "Confidence", "Status")
        self.attendance_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        
        for col in columns:
            self.attendance_tree.heading(col, text=col)
            if col == "Subject":
                self.attendance_tree.column(col, width=150)
            else:
                self.attendance_tree.column(col, width=120)
        
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.attendance_tree.yview)
        self.attendance_tree.configure(yscrollcommand=scrollbar.set)
        
        self.attendance_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Load initial data
        self.show_all_attendance()
    
    def create_users_tab(self):
        """Create user management tab"""
        # User list
        list_frame = ttk.LabelFrame(self.users_frame, text="Registered Users")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        columns = ("User ID", "Name", "Email", "Department", "Registered Date")
        self.users_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.users_tree.heading(col, text=col)
            self.users_tree.column(col, width=150)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.users_tree.yview)
        self.users_tree.configure(yscrollcommand=scrollbar.set)
        
        self.users_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons
        button_frame = ttk.Frame(self.users_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(
            button_frame, 
            text="Refresh", 
            command=self.refresh_users
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame, 
            text="Delete User", 
            command=self.delete_user_action
        ).pack(side=tk.LEFT, padx=5)
        
        # Load users
        self.refresh_users()
    
    def create_reports_tab(self):
        """Create reports tab"""
        main_frame = ttk.Frame(self.reports_frame)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        ttk.Label(
            main_frame, 
            text="Generate Attendance Reports", 
            font=("Arial", 14, "bold")
        ).pack(pady=10)
        
        # Report options
        options_frame = ttk.LabelFrame(main_frame, text="Report Options")
        options_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(options_frame, text="Start Date:").grid(row=0, column=0, padx=5, pady=5)
        self.report_start_date = ttk.Entry(options_frame, width=20)
        self.report_start_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.report_start_date.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(options_frame, text="End Date:").grid(row=0, column=2, padx=5, pady=5)
        self.report_end_date = ttk.Entry(options_frame, width=20)
        self.report_end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.report_end_date.grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Label(options_frame, text="User ID (optional):").grid(row=1, column=0, padx=5, pady=5)
        self.report_user_id = ttk.Entry(options_frame, width=20)
        self.report_user_id.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(options_frame, text="Subject (optional):").grid(row=1, column=2, padx=5, pady=5)
        self.report_subject_var = tk.StringVar()
        self.report_subject_combo = ttk.Combobox(
            options_frame,
            textvariable=self.report_subject_var,
            values=["Cognitive Technology", "Wireless Sensor Network", "Ethics In Data Science", "Data Modelling and Visualisation"],
            state="readonly",
            width=20
        )
        self.report_subject_combo.grid(row=1, column=3, padx=5, pady=5)
        
        # Generate button
        ttk.Button(
            main_frame, 
            text="Generate Excel Report", 
            command=self.generate_report
        ).pack(pady=20)
        
        # Report preview
        self.report_text = scrolledtext.ScrolledText(
            main_frame, 
            height=20, 
            width=80,
            wrap=tk.WORD
        )
        self.report_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def start_camera(self):
        """Start camera feed"""
        import sys
        # Release existing capture if any
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None

        self.video_label.config(text="Connecting to camera...")
        self.root.update_idletasks()

        try:
            # On Windows, CAP_DSHOW is often more reliable than the default
            use_dshow = getattr(config, "USE_DSHOW_WINDOWS", True) and sys.platform == "win32"
            if use_dshow:
                print("Trying CAP_DSHOW backend...")
                self.cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
            else:
                print("Trying default backend...")
                self.cap = cv2.VideoCapture(config.CAMERA_INDEX)

            if not self.cap.isOpened():
                print("Failed to open camera with default index. Trying alternative indices...")
                # Try alternative camera indices
                for i in range(1, 5):
                    if use_dshow:
                        print(f"Trying CAP_DSHOW backend with index {i}...")
                        self.cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
                    else:
                        print(f"Trying default backend with index {i}...")
                        self.cap = cv2.VideoCapture(i)
                    if self.cap.isOpened():
                        print(f"Camera opened successfully with index {i}.")
                        break

                if not self.cap.isOpened():
                    self.video_label.config(
                        text="Camera not available.\n\nClick 'Start Camera' to retry.\n\nCheck: cable, permissions, other apps using camera."
                    )
                    messagebox.showerror("Error", "Could not open camera. Please check your camera connection and try 'Start Camera' again.")
                    return

            print("Camera initialized successfully.")
            # Apply desired resolution and frame rate
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
            self.cap.set(cv2.CAP_PROP_FPS, getattr(config, "FRAME_RATE", 30))
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce latency
            self.update_camera()
        except Exception as e:
            self.video_label.config(text=f"Camera error: {str(e)}\n\nClick 'Start Camera' to retry.")
            messagebox.showerror("Error", f"Failed to initialize camera: {str(e)}")
    
    def update_camera(self):
        """Update camera frame"""
        if self.cap is not None and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret or frame is None:
                print("Warning: Blank frame received from camera.")
                self.video_label.config(text="Camera is active but not capturing frames. Check lighting or camera settings.")
                return

            self.current_frame = frame.copy()
            # Only update display if recognition is not active (to avoid conflicts)
            if not self.is_camera_active:
                try:
                    # Resize frame for display to match the new resolution
                    display_frame = cv2.resize(frame, (config.FRAME_WIDTH, config.FRAME_HEIGHT))
                    display_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(display_frame)
                    imgtk = ImageTk.PhotoImage(image=img)
                    self.video_label.imgtk = imgtk
                    self.video_label.configure(image=imgtk, text="")
                except Exception as e:
                    print(f"Error displaying frame: {str(e)}")
        elif self.cap is None and hasattr(self, "video_label"):
            # Camera never started; don't keep scheduling
            return

        # Schedule the next frame update based on the frame rate
        self.root.after(int(1000 / config.FRAME_RATE), self.update_camera)
    
    def start_recognition(self):
        """Start face recognition"""
        # Ensure camera is available; try to (re)start if needed
        if self.cap is None or not self.cap.isOpened():
            self.start_camera()
            if self.cap is None or not self.cap.isOpened():
                messagebox.showerror("Error", "Camera is not available. Please check your camera connection.")
                return
        
        # Check if there are any registered users
        db = DatabaseManager()
        users = db.get_all_users()
        db.close()
        
        if len(users) == 0:
            messagebox.showwarning("Warning", "No users registered. Please register at least one user first.")
            return
        
        self.is_camera_active = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_indicator.config(text="● Active - Recognizing...", foreground="green")
        self.log_status("Recognition started. Looking for faces...")
        self.log_status(f"Registered users: {len(users)}")
        self.recognition_thread = threading.Thread(target=self.recognition_loop, daemon=True)
        self.recognition_thread.start()
    
    def stop_recognition(self):
        """Stop face recognition"""
        self.is_camera_active = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_indicator.config(text="● Stopped", foreground="gray")
        self.log_status("Recognition stopped.")
    
    def recognition_loop(self):
        """Main recognition loop"""
        last_recognized_time = {}
        consecutive_frames = {}  # user_id -> consecutive confidence frames
        frame_count = 0
        REQUIRED_CONSECUTIVE_FRAMES = 5  # helps avoid wrong-person matches
        FRAME_SKIP = getattr(config, "RECOGNITION_FRAME_SKIP", 4)
        last_results = []  # cache last recognition results
        detection_scale = getattr(config, "DETECTION_SCALE", 0.5)  # process smaller frame for speed
        
        while self.is_camera_active:
            if self.current_frame is not None:
                try:
                    frame_count += 1  # increment every frame so we skip heavy work on some frames
                    # Only run heavy recognition on every Nth frame to reduce lag
                    if frame_count % FRAME_SKIP == 0:
                        # Run detection on downscaled frame for speed, then scale locations back
                        h, w = self.current_frame.shape[:2]
                        small_w = max(64, int(w * detection_scale))
                        small_h = max(48, int(h * detection_scale))
                        small_frame = cv2.resize(self.current_frame, (small_w, small_h))
                        results = self.face_system.process_frame(small_frame)
                        # Scale face locations back to full-frame coordinates for drawing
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
                    else:
                        results = last_results
                    
                    # Draw results on frame
                    display_frame = self.current_frame.copy()
                    display_frame = self.face_system.draw_results(
                        display_frame, 
                        results, 
                        show_landmarks=getattr(config, 'SHOW_FACE_LANDMARKS', True)
                    )
                    
                    # Update display (thread-safe GUI update)
                    display_frame = cv2.resize(display_frame, (640, 480))
                    display_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(display_frame)
                    imgtk = ImageTk.PhotoImage(image=img)
                    
                    # Use root.after to update GUI from thread
                    self.root.after(0, lambda: self.update_video_display(imgtk))
                    
                    # Process recognition results
                    for result in results:
                        if result['user_id']:
                            user_id = result['user_id']
                            name = result['name']
                            confidence = result.get('confidence', 0.0)
                            
                            # Track consecutive frames for this user
                            if confidence >= config.MIN_FACE_DETECTION_CONFIDENCE:
                                consecutive_frames[user_id] = consecutive_frames.get(user_id, 0) + 1
                            else:
                                consecutive_frames[user_id] = 0
                            
                            # Only consider marking attendance after enough stable frames
                            if consecutive_frames.get(user_id, 0) < REQUIRED_CONSECUTIVE_FRAMES:
                                continue
                            
                            # Prevent rapid duplicate marking - check last-attendance time
                            should_mark = False
                            now = datetime.now()
                            last_time = last_recognized_time.get(user_id)
                            if last_time is None or (now - last_time).total_seconds() > 2:
                                should_mark = True
                            
                            if should_mark:
                                subject = self.subject_var.get()
                                success, message = self.attendance_manager.process_recognition_result(result, subject=subject)
                                
                                # Logging helpers (capture variables)
                                def log_success(n=name, c=confidence):
                                    self.log_status(f"✓ {n} - Attendance marked (Confidence: {c:.2f})")
                                
                                def log_error(msg=message):
                                    self.log_status(f"✗ {msg}")
                                
                                if success:
                                    self.root.after(0, log_success)
                                    self.root.after(0, self.update_summary)
                                    last_recognized_time[user_id] = now
                                    # Reset counter to avoid immediate re-trigger
                                    consecutive_frames[user_id] = 0
                                else:
                                    self.root.after(0, log_error)
                        else:
                            # Face detected but not recognized
                            if frame_count % 50 == 0:  # Log occasionally to avoid spam
                                self.root.after(0, lambda: self.log_status("Face detected but not recognized"))
                    
                except Exception as e:
                    error_msg = str(e)
                    self.root.after(0, lambda msg=error_msg: self.log_status(f"Error in recognition: {msg}"))
            
            import time
            # Slightly faster loop to reduce visible lag while still limiting CPU
            time.sleep(0.05)
    
    def update_video_display(self, imgtk):
        """Thread-safe video display update"""
        try:
            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)
        except:
            pass  # Ignore errors if widget is destroyed
    
    def log_status(self, message):
        """Log status message"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.status_text.see(tk.END)
    
    def clear_status_fresh(self):
        """Clear all status messages and start fresh logging"""
        self.status_text.delete(1.0, tk.END)
        self.log_status("Status cleared - Starting fresh session")
        self.log_status(f"System ready at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.update_summary()
    
    def update_summary(self):
        """Update today's attendance summary"""
        records = self.attendance_manager.get_today_attendance()
        total = len(records)
        present = len([r for r in records if r.status == 'Present'])
        self.summary_label.config(text=f"Total: {total} | Present: {present}")
    
    def register_user_action(self):
        """Handle user registration"""
        user_id = self.reg_entries['user_id'].get().strip()
        name = self.reg_entries['name'].get().strip()
        email = self.reg_entries['email'].get().strip()
        phone = self.reg_entries['phone'].get().strip()
        department = self.reg_entries['department'].get().strip()
        num_samples = self.samples_var.get()
        
        if not user_id or not name:
            messagebox.showerror("Error", "User ID and Name are required")
            return
        
        # Run registration in a separate thread to avoid blocking GUI
        def register():
            self.reg_status_label.config(text="Registering user... Please wait.", foreground="blue")
            success, message = self.registration.register_user(
                user_id, name, email, phone, department, num_samples
            )
            if success:
                self.reg_status_label.config(text=message, foreground="green")
                # Clear form
                for entry in self.reg_entries.values():
                    entry.delete(0, tk.END)
                # Reload known faces
                self.face_system.load_known_faces()
                self.refresh_users()
            else:
                self.reg_status_label.config(text=message, foreground="red")
        
        threading.Thread(target=register, daemon=True).start()
    
    def filter_attendance(self):
        """Filter attendance records"""
        user_id = self.filter_user_id.get().strip()
        date_str = self.filter_date.get().strip()
        subject = self.filter_subject_var.get().strip()
        
        # Clear existing items
        for item in self.attendance_tree.get_children():
            self.attendance_tree.delete(item)
        
        db = DatabaseManager()
        records = []
        
        if subject != "All":
            # Filter by subject first
            if date_str:
                try:
                    date = datetime.strptime(date_str, "%Y-%m-%d").date()
                    records = db.get_attendance_by_subject(subject, date, date)
                except:
                    records = db.get_attendance_by_subject(subject)
            else:
                records = db.get_attendance_by_subject(subject)
            
            # Further filter by user ID if specified
            if user_id:
                records = [r for r in records if r.user_id == user_id]
        else:
            # No subject filter - use existing logic
            if user_id:
                user = db.get_user(user_id)
                if user:
                    records = db.get_attendance_by_user(user_id)
                else:
                    records = []
            else:
                if date_str:
                    try:
                        date = datetime.strptime(date_str, "%Y-%m-%d").date()
                        records = db.get_attendance_by_date(date)
                    except:
                        records = db.get_all_attendance()
                else:
                    records = db.get_all_attendance()
        
        for record in records:
            self.attendance_tree.insert(
                "", tk.END,
                values=(
                    record.id,
                    record.user_id,
                    record.name,
                    record.date.strftime("%Y-%m-%d"),
                    record.date.strftime("%H:%M:%S"),
                    record.subject or "N/A",
                    f"{record.confidence:.2f}" if record.confidence else "N/A",
                    record.status
                )
            )
        
        db.close()
    
    def show_all_attendance(self):
        """Show all attendance records"""
        self.filter_user_id.delete(0, tk.END)
        self.filter_date.delete(0, tk.END)
        self.filter_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.filter_subject_combo.set("All")
        self.filter_attendance()
    
    def refresh_users(self):
        """Refresh user list"""
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
        
        db = DatabaseManager()
        users = db.get_all_users()
        for user in users:
            self.users_tree.insert(
                "", tk.END,
                values=(
                    user.user_id,
                    user.name,
                    user.email or "",
                    user.department or "",
                    user.registered_date.strftime("%Y-%m-%d %H:%M:%S")
                )
            )
        db.close()
    
    def toggle_landmarks(self):
        """Toggle face landmark display on/off"""
        config.SHOW_FACE_LANDMARKS = self.show_landmarks_var.get()
        status = "enabled" if config.SHOW_FACE_LANDMARKS else "disabled"
        self.log_status(f"Face landmarks {status}")
    
    def delete_user_action(self):
        """Delete selected user"""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user to delete")
            return
        
        item = self.users_tree.item(selection[0])
        user_id = item['values'][0]
        
        if messagebox.askyesno("Confirm", f"Delete user {user_id}?"):
            db = DatabaseManager()
            success, message = db.delete_user(user_id)
            db.close()
            if success:
                messagebox.showinfo("Success", message)
                self.refresh_users()
                self.face_system.load_known_faces()
            else:
                messagebox.showerror("Error", message)
    
    def generate_report(self):
        """Generate attendance report"""
        from reports import generate_attendance_report, generate_excel_report
        
        start_date_str = self.report_start_date.get().strip()
        end_date_str = self.report_end_date.get().strip()
        user_id = self.report_user_id.get().strip() or None
        subject = self.report_subject_var.get().strip() or None
        
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date() if start_date_str else None
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date() if end_date_str else None
        except:
            messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
            return
        
        # Generate text report for preview
        report_text = generate_attendance_report(start_date, end_date, user_id, subject)
        self.report_text.delete(1.0, tk.END)
        self.report_text.insert(1.0, report_text)
        
        # Generate Excel report
        filename = generate_excel_report(start_date, end_date, user_id, subject)
        if filename:
            messagebox.showinfo("Success", f"Excel report generated: {filename}")
    
    def on_closing(self):
        """Handle window closing"""
        self.is_camera_active = False
        if self.cap:
            self.cap.release()
        self.attendance_manager.close()
        self.registration.close()
        self.root.destroy()


def main():
    """Main function to run the GUI"""
    root = tk.Tk()
    app = AttendanceGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()

