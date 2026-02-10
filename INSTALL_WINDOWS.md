# Windows Installation Guide

## Quick Install

If you encounter issues installing `dlib` from `requirements.txt`, use this step-by-step approach:

### Method 1: Install all packages (Recommended)

```powershell
# Install all packages except dlib first
pip install opencv-python==4.8.1.78 numpy==1.24.3 Pillow==10.0.1 sqlalchemy==2.0.23 pandas==2.1.1 reportlab==4.0.7

# Install dlib (will use pre-built wheel)
pip install dlib

# Install face-recognition
pip install face-recognition==1.3.0
```

### Method 2: Use requirements.txt with modification

If `dlib==19.24.2` fails to build, edit `requirements.txt` and change:
```
dlib==19.24.2
```
to:
```
dlib>=19.7
```

Then run:
```powershell
pip install -r requirements.txt
```

## Why dlib installation fails

`dlib` requires compilation from source on Windows, which needs:
- Visual Studio Build Tools (C++ compiler)
- CMake
- Proper configuration

**Solution**: Use pre-built wheels by installing `dlib` without a specific version, or use `dlib>=19.7` which allows pip to find compatible pre-built wheels.

## Verify Installation

After installation, verify all packages are installed:

```powershell
python -c "import cv2; import face_recognition; import dlib; print('All packages installed successfully!')"
```

## Run the Application

```powershell
python main.py
```

