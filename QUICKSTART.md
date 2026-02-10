# Quick Start Guide

## Installation (5 minutes)

1. **Install Python 3.8+** (if not already installed)
   - Download from https://www.python.org/downloads/

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python main.py
   ```

## First Steps

### Step 1: Register Your First User
1. Click on **"User Registration"** tab
2. Enter:
   - User ID: `user001`
   - Name: `John Doe`
   - (Optional fields can be left blank)
3. Click **"Register User"**
4. When camera window opens:
   - Position your face in front of the camera
   - Press **SPACE** 5 times to capture samples
   - Wait for "User registered successfully" message

### Step 2: Test Attendance
1. Click on **"Live Attendance"** tab
2. Click **"Start Recognition"**
3. Look at the camera
4. Your attendance should be automatically marked!
5. Check the status panel for confirmation

### Step 3: View Attendance
1. Click on **"View Attendance"** tab
2. You should see your attendance record

## Tips for Best Results

- **Good Lighting**: Ensure your face is well-lit
- **Face the Camera**: Look directly at the camera
- **Multiple Samples**: Capture 5-7 samples during registration for better accuracy
- **Stable Position**: Keep your face steady during recognition

## Troubleshooting

**Camera not working?**
- Check if another app is using the camera
- Try changing `CAMERA_INDEX` in `config.py` to 1 or 2

**Low recognition accuracy?**
- Re-register with more samples (7-10)
- Ensure good lighting
- Try using CNN model in `config.py` (slower but more accurate)

**Installation errors?**
- On Windows: You may need Visual Studio Build Tools for dlib
- Alternative: Use `pip install dlib-binary` instead

## Next Steps

- Register more users
- Generate attendance reports
- Customize settings in `config.py`
- Explore all tabs in the GUI

Enjoy using the Face Recognition Attendance System!

