"""
Attendance logging module with duplicate detection
"""
from datetime import datetime, timedelta
from typing import Tuple
from database import DatabaseManager
from face_recognition_module import FaceRecognitionSystem
import config


class AttendanceManager:
    """Manage attendance logging and tracking"""
    
    def __init__(self):
        self.db = DatabaseManager()
        self.face_system = FaceRecognitionSystem()
    
    def mark_attendance(
        self, 
        user_id: str, 
        name: str, 
        confidence: float,
        subject: str = None,
        prevent_duplicates: bool = True
    ) -> Tuple[bool, str]:
        """Mark attendance for a recognized user"""
        # Check for recent attendance to prevent duplicates
        if prevent_duplicates:
            recent_attendance = self.db.get_recent_attendance(
                user_id, 
                config.ATTENDANCE_WINDOW_MINUTES
            )
            if recent_attendance:
                return False, f"Attendance already marked for {name} within the last {config.ATTENDANCE_WINDOW_MINUTES} minutes"
        
        # Determine status (can be extended for late/early logic)
        status = 'Present'
        current_time = datetime.now()
        
        # You can add logic here to determine if late based on time
        # For example, if current_time.hour > 9: status = 'Late'
        
        # Mark attendance
        success, message = self.db.mark_attendance(
            user_id=user_id,
            name=name,
            confidence=confidence,
            status=status,
            subject=subject
        )
        
        return success, message
    
    def process_recognition_result(self, result: dict, subject: str = None, prevent_duplicates: bool = True) -> Tuple[bool, str]:
        """Process a face recognition result and mark attendance"""
        if result['user_id'] and result['confidence'] >= config.MIN_FACE_DETECTION_CONFIDENCE:
            return self.mark_attendance(
                user_id=result['user_id'],
                name=result['name'],
                confidence=result['confidence'],
                subject=subject,
                prevent_duplicates=prevent_duplicates
            )
        else:
            return False, "Face not recognized or confidence too low"
    
    def get_today_attendance(self):
        """Get all attendance records for today"""
        today = datetime.now().date()
        return self.db.get_attendance_by_date(today)
    
    def get_user_attendance_stats(self, user_id: str, start_date=None, end_date=None):
        """Get attendance statistics for a user"""
        records = self.db.get_attendance_by_user(user_id, start_date, end_date)
        
        total = len(records)
        present = len([r for r in records if r.status == 'Present'])
        late = len([r for r in records if r.status == 'Late'])
        absent = total - present - late
        
        return {
            'total': total,
            'present': present,
            'late': late,
            'absent': absent,
            'attendance_rate': (present / total * 100) if total > 0 else 0
        }
    
    def close(self):
        """Close database connection"""
        self.db.close()

