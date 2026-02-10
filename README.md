# Face Recognition-Based Attendance Management System

A comprehensive attendance management system that uses real-time face recognition to automatically record and manage attendance. The system utilizes computer vision and machine learning techniques to detect and identify faces with high accuracy.

## Features

### Core Features
- **Real-time Face Detection**: Detects faces in real-time using webcam feed
- **Face Recognition**: Identifies registered users using deep learning-based face recognition
- **Automatic Attendance Logging**: Marks attendance automatically upon successful identification
- **Duplicate Prevention**: Prevents duplicate attendance entries within a configurable time window
- **User Registration**: Register new users with face dataset collection
- **Database Storage**: Secure storage of user data and attendance records
- **GUI Dashboard**: User-friendly graphical interface for all operations

### Additional Features
- **Attendance Reports**: Generate text and PDF reports with filtering options
- **User Management**: View, update, and delete registered users
- **Attendance History**: View attendance records with date and user filters
- **Confidence Scoring**: Tracks recognition confidence for each attendance record
- **Multiple Face Samples**: Captures multiple samples during registration for better accuracy

## Technology Stack

- **Python 3.8+**: Core programming language
- **OpenCV**: Computer vision and camera operations
- **face_recognition**: Deep learning-based face recognition (uses dlib)
- **SQLAlchemy**: Database ORM for data management
- **SQLite**: Lightweight database for data storage
- **Tkinter**: GUI framework
- **Pillow**: Image processing
- **ReportLab**: PDF report generation
- **NumPy**: Numerical operations

## Installation

### Prerequisites
- Python 3.8 or higher
- Webcam/camera
- Windows/Linux/macOS

### Step 1: Clone or Download the Project
```bash
cd "Attendance System Mark2"
```

### Step 2: Install Dependencies

**For Windows:**
```bash
pip install -r requirements.txt
```

**Note**: If you encounter issues installing `dlib` on Windows, you may need to:
1. Install Visual Studio Build Tools
2. Or use a pre-built wheel:
```bash
pip install dlib-binary
```

**For Linux:**
```bash
sudo apt-get update
sudo apt-get install cmake libopenblas-dev liblapack-dev
pip install -r requirements.txt
```

**For macOS:**
```bash
brew install cmake
pip install -r requirements.txt
```

### Step 3: Run the Application
```bash
python main.py
```

## Usage Guide

### 1. User Registration

1. Navigate to the **"User Registration"** tab
2. Fill in the user details:
   - User ID (required, unique)
   - Name (required)
   - Email (optional)
   - Phone (optional)
   - Department (optional)
3. Set the number of face samples (3-10, default: 5)
4. Click **"Register User"**
5. When prompted, position your face in front of the camera
6. Press **SPACE** to capture each sample
7. Wait for all samples to be captured
8. The system will automatically create face encodings and register the user

### 2. Live Attendance

1. Navigate to the **"Live Attendance"** tab
2. Ensure your camera is connected and working
3. Click **"Start Recognition"**
4. The system will detect and recognize faces in real-time
5. When a registered user is recognized, attendance is automatically marked
6. Status updates appear in the status panel
7. Click **"Stop Recognition"** to stop the process

### 3. View Attendance

1. Navigate to the **"View Attendance"** tab
2. Use filters to view specific records:
   - Enter User ID to filter by user
   - Enter Date (YYYY-MM-DD) to filter by date
3. Click **"Filter"** to apply filters
4. Click **"Show All"** to view all records
5. Records are displayed in a table with:
   - User ID
   - Name
   - Date and Time
   - Recognition Confidence
   - Status

### 4. User Management

1. Navigate to the **"User Management"** tab
2. View all registered users in the table
3. Click **"Refresh"** to reload the user list
4. Select a user and click **"Delete User"** to remove them
   - Note: This performs a soft delete (marks as inactive)

### 5. Generate Reports

1. Navigate to the **"Reports"** tab
2. Set the date range:
   - Start Date (YYYY-MM-DD)
   - End Date (YYYY-MM-DD)
3. Optionally enter a User ID for user-specific reports
4. Click **"Generate PDF Report"**
5. The report will be generated and saved as a PDF file
6. A text preview is also displayed in the text area

## Configuration

Edit `config.py` to customize system settings:

```python
# Face recognition settings
TOLERANCE = 0.6  # Lower = more strict (0.6 is default)
MODEL = "hog"    # "hog" (faster) or "cnn" (more accurate)

# Camera settings
CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# Attendance settings
ATTENDANCE_WINDOW_MINUTES = 5  # Prevent duplicates within this window
MIN_FACE_DETECTION_CONFIDENCE = 0.5
```

## Project Structure

```
Attendance System Mark2/
├── main.py                      # Main entry point
├── config.py                    # Configuration settings
├── database.py                  # Database models and operations
├── face_recognition_module.py   # Face detection and recognition
├── user_registration.py         # User registration functionality
├── attendance.py                # Attendance logging and management
├── gui.py                       # Graphical user interface
├── reports.py                   # Report generation
├── requirements.txt             # Python dependencies
├── README.md                    # This file
├── attendance_system.db         # SQLite database (created automatically)
├── face_encodings/              # Stored face encodings (created automatically)
└── face_images/                 # Captured face samples (created automatically)
```

## Database Schema

### Users Table
- `id`: Primary key
- `user_id`: Unique user identifier
- `name`: User's full name
- `email`: Email address
- `phone`: Phone number
- `department`: Department/division
- `face_encoding_path`: Path to face encoding file
- `registered_date`: Registration timestamp
- `is_active`: Active status flag

### Attendance Table
- `id`: Primary key
- `user_id`: User identifier
- `name`: User's name
- `date`: Attendance timestamp
- `confidence`: Recognition confidence score
- `status`: Attendance status (Present, Late, Absent)
- `notes`: Additional notes

## Security Features

- **Duplicate Prevention**: Time-based window prevents duplicate attendance
- **Confidence Threshold**: Minimum confidence required for attendance marking
- **Soft Delete**: Users are marked inactive rather than permanently deleted
- **Data Validation**: Input validation for user registration

## Performance Optimization

- **HOG Model**: Faster face detection (default)
- **CNN Model**: More accurate but slower (change in config.py)
- **Multi-sample Encoding**: Averages multiple face samples for better accuracy
- **Efficient Database Queries**: Optimized queries with indexing

## Troubleshooting

### Camera Not Working
- Check if camera is connected and not used by another application
- Try changing `CAMERA_INDEX` in `config.py` (0, 1, 2, etc.)
- Ensure camera permissions are granted

### Low Recognition Accuracy
- Increase number of samples during registration (5-10 recommended)
- Ensure good lighting conditions
- Use CNN model for better accuracy (slower)
- Adjust `TOLERANCE` in `config.py`

### Installation Issues
- Ensure Python 3.8+ is installed
- For dlib issues on Windows, use pre-built wheels or install Visual Studio Build Tools
- For Linux, install system dependencies: `cmake`, `libopenblas-dev`, `liblapack-dev`

### Database Errors
- Delete `attendance_system.db` to reset the database
- Ensure write permissions in the project directory

## Future Enhancements

- Cloud integration for remote access
- Multi-camera support
- Real-time notifications
- Advanced analytics and dashboards
- Mobile app integration
- Biometric security enhancements
- Export to Excel/CSV
- Automated email reports

## License

This project is open source and available for educational and commercial use.

## Support

For issues, questions, or contributions, please refer to the project documentation or create an issue in the repository.

## Acknowledgments

- Built with OpenCV and face_recognition libraries
- Uses dlib for deep learning face recognition
- SQLAlchemy for database management

---

**Version**: 2.0  
**Last Updated**: 2024

