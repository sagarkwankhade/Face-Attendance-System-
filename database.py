"""
Database module for storing users and attendance records
"""
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import config

Base = declarative_base()


class User(Base):
    """User model for storing registered users"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    email = Column(String(100))
    phone = Column(String(20))
    department = Column(String(100))
    face_encoding_path = Column(String(255))
    registered_date = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)


class Attendance(Base):
    """Attendance model for storing attendance records"""
    __tablename__ = 'attendance'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(50), nullable=False)
    name = Column(String(100), nullable=False)
    date = Column(DateTime, default=datetime.now, nullable=False)
    confidence = Column(Float)  # Recognition confidence score
    status = Column(String(20), default='Present')  # Present, Late, Absent
    subject = Column(String(100))  # Subject for attendance
    notes = Column(String(255))


class DatabaseManager:
    """Database manager for handling all database operations"""
    
    def __init__(self, db_name=config.DATABASE_NAME):
        self.engine = create_engine(f'sqlite:///{db_name}', echo=False)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()
    
    def add_user(self, user_id, name, email=None, phone=None, department=None, face_encoding_path=None):
        """Add a new user to the database"""
        try:
            user = User(
                user_id=user_id,
                name=name,
                email=email,
                phone=phone,
                department=department,
                face_encoding_path=face_encoding_path
            )
            self.session.add(user)
            self.session.commit()
            return True, "User added successfully"
        except Exception as e:
            self.session.rollback()
            return False, str(e)
    
    def get_user(self, user_id):
        """Get user by user_id"""
        return self.session.query(User).filter_by(user_id=user_id).first()
    
    def get_all_users(self):
        """Get all active users"""
        return self.session.query(User).filter_by(is_active=True).all()
    
    def update_user(self, user_id, **kwargs):
        """Update user information"""
        try:
            user = self.get_user(user_id)
            if user:
                for key, value in kwargs.items():
                    if hasattr(user, key):
                        setattr(user, key, value)
                self.session.commit()
                return True, "User updated successfully"
            return False, "User not found"
        except Exception as e:
            self.session.rollback()
            return False, str(e)
    
    def delete_user(self, user_id):
        """Soft delete user (set is_active to False)"""
        return self.update_user(user_id, is_active=False)
    
    def mark_attendance(self, user_id, name, confidence=None, status='Present', subject=None, notes=None):
        """Mark attendance for a user"""
        try:
            attendance = Attendance(
                user_id=user_id,
                name=name,
                confidence=confidence,
                status=status,
                subject=subject,
                notes=notes
            )
            self.session.add(attendance)
            self.session.commit()
            return True, "Attendance marked successfully"
        except Exception as e:
            self.session.rollback()
            return False, str(e)
    
    def get_attendance_by_user(self, user_id, start_date=None, end_date=None):
        """Get attendance records for a specific user"""
        query = self.session.query(Attendance).filter_by(user_id=user_id)
        if start_date:
            query = query.filter(Attendance.date >= start_date)
        if end_date:
            query = query.filter(Attendance.date <= end_date)
        return query.order_by(Attendance.date.desc()).all()
    
    def get_attendance_by_date(self, date):
        """Get all attendance records for a specific date"""
        start = datetime.combine(date, datetime.min.time())
        end = datetime.combine(date, datetime.max.time())
        return self.session.query(Attendance).filter(
            Attendance.date >= start,
            Attendance.date <= end
        ).all()
    
    def get_attendance_by_subject(self, subject, start_date=None, end_date=None):
        """Get attendance records for a specific subject"""
        query = self.session.query(Attendance).filter_by(subject=subject)
        if start_date:
            query = query.filter(Attendance.date >= start_date)
        if end_date:
            query = query.filter(Attendance.date <= end_date)
        return query.order_by(Attendance.date.desc()).all()
    
    def get_recent_attendance(self, user_id, minutes=config.ATTENDANCE_WINDOW_MINUTES):
        """Get recent attendance within specified minutes to prevent duplicates"""
        from datetime import timedelta
        cutoff_time = datetime.now() - timedelta(minutes=minutes)
        return self.session.query(Attendance).filter(
            Attendance.user_id == user_id,
            Attendance.date >= cutoff_time
        ).first()
    
    def get_all_attendance(self, start_date=None, end_date=None):
        """Get all attendance records"""
        query = self.session.query(Attendance)
        if start_date:
            query = query.filter(Attendance.date >= start_date)
        if end_date:
            query = query.filter(Attendance.date <= end_date)
        return query.order_by(Attendance.date.desc()).all()
    
    def close(self):
        """Close database session"""
        self.session.close()

