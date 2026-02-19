"""
Report generation module for attendance reports
"""
from datetime import datetime, date
from database import DatabaseManager
import pandas as pd
import os


class ReportManager:
    """Manage report generation for attendance system"""
    
    def generate_report(self, start_date=None, end_date=None, user_id=None, subject=None):
        """Generate report data for web interface"""
        db = DatabaseManager()
        
        try:
            if user_id:
                records = db.get_attendance_by_user(user_id, start_date, end_date)
                user = db.get_user(user_id)
                title = f"Attendance Report for {user.name if user else user_id}"
            elif subject:
                records = db.get_attendance_by_subject(subject, start_date, end_date)
                title = f"Attendance Report for {subject}"
            else:
                records = db.get_all_attendance()
                if start_date and end_date:
                    records = [r for r in records if start_date <= r.date.date() <= end_date]
                title = "Overall Attendance Report"
            
            # Convert to list of dictionaries for JSON response
            report_data = []
            for record in records:
                report_data.append({
                    'ID': record.id,
                    'User ID': record.user_id,
                    'Name': record.name,
                    'Date': record.date.strftime("%Y-%m-%d"),
                    'Time': record.date.strftime("%H:%M:%S"),
                    'Subject': record.subject or "N/A",
                    'Confidence': f"{record.confidence:.2f}" if record.confidence else "N/A",
                    'Status': record.status
                })
            
            db.close()
            return report_data
            
        except Exception as e:
            db.close()
            raise e


def generate_attendance_report(start_date=None, end_date=None, user_id=None, subject=None) -> str:
    """Generate text-based attendance report"""
    db = DatabaseManager()
    
    if user_id:
        records = db.get_attendance_by_user(user_id, start_date, end_date)
        user = db.get_user(user_id)
        title = f"Attendance Report for {user.name if user else user_id}"
    elif subject:
        records = db.get_attendance_by_subject(subject, start_date, end_date)
        title = f"Attendance Report for {subject}"
    else:
        records = db.get_all_attendance(start_date, end_date)
        title = "All Users Attendance Report"
    
    db.close()
    
    report = f"{title}\n"
    report += "=" * 60 + "\n"
    if start_date:
        report += f"Start Date: {start_date}\n"
    if end_date:
        report += f"End Date: {end_date}\n"
    if subject:
        report += f"Subject: {subject}\n"
    report += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    report += "=" * 60 + "\n\n"
    
    if not records:
        report += "No attendance records found.\n"
        return report
    
    # Group by date
    by_date = {}
    for record in records:
        date_key = record.date.date()
        if date_key not in by_date:
            by_date[date_key] = []
        by_date[date_key].append(record)
    
    # Generate report
    total_records = 0
    for date_key in sorted(by_date.keys(), reverse=True):
        report += f"\nDate: {date_key}\n"
        report += "-" * 60 + "\n"
        report += f"{'User ID':<15} {'Name':<20} {'Time':<10} {'Status':<10} {'Subject':<15} {'Confidence':<10}\n"
        report += "-" * 60 + "\n"
        
        for record in sorted(by_date[date_key], key=lambda x: x.date):
            report += f"{record.user_id:<15} {record.name:<20} "
            report += f"{record.date.strftime('%H:%M:%S'):<10} {record.status:<10} "
            report += f"{record.subject or 'N/A':<15} {record.confidence:.2f if record.confidence else 'N/A':<10}\n"
            total_records += 1
        
        report += "\n"
    
    report += f"\nTotal Records: {total_records}\n"
    
    return report


def generate_excel_report(start_date=None, end_date=None, user_id=None, subject=None) -> str:
    """Generate Excel attendance report student name wise"""
    db = DatabaseManager()
    
    if user_id:
        records = db.get_attendance_by_user(user_id, start_date, end_date)
        user = db.get_user(user_id)
        title = f"Attendance Report for {user.name if user else user_id}"
    elif subject:
        records = db.get_attendance_by_subject(subject, start_date, end_date)
        title = f"Attendance Report for {subject}"
    else:
        records = db.get_all_attendance(start_date, end_date)
        title = "All Users Attendance Report"
    
    db.close()
    
    # Create Excel filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"attendance_report_{timestamp}.xlsx"
    
    if not records:
        # Create empty Excel file with message
        df = pd.DataFrame({"Message": ["No attendance records found."]})
        df.to_excel(filename, index=False, sheet_name='No Data')
        return filename
    
    # Convert records to DataFrame
    data = []
    for record in records:
        data.append({
            'User ID': record.user_id,
            'Name': record.name,
            'Date': record.date.strftime('%Y-%m-%d'),
            'Time': record.date.strftime('%H:%M:%S'),
            'Status': record.status,
            'Subject': record.subject or 'N/A',
            'Confidence': f"{record.confidence:.2f}" if record.confidence else "N/A"
        })
    
    df = pd.DataFrame(data)
    
    # Group by student name for summary
    summary_data = []
    student_groups = df.groupby('Name')
    
    for name, group in student_groups:
        total_classes = len(group)
        present_count = len(group[group['Status'] == 'Present'])
        attendance_percentage = (present_count / total_classes * 100) if total_classes > 0 else 0
        
        # Get subjects attended
        subjects = ', '.join(sorted(set(group['Subject'].tolist())))
        
        summary_data.append({
            'Student Name': name,
            'User ID': group['User ID'].iloc[0],
            'Total Classes': total_classes,
            'Present': present_count,
            'Attendance %': f"{attendance_percentage:.1f}%",
            'Subjects': subjects
        })
    
    summary_df = pd.DataFrame(summary_data)
    
    # Create Excel writer with multiple sheets
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        # Detailed attendance sheet
        df.to_excel(writer, sheet_name='Detailed Attendance', index=False)
        
        # Summary by student sheet
        summary_df.to_excel(writer, sheet_name='Student Summary', index=False)
        
        # Get workbook and adjust column widths
        workbook = writer.book
        
        # Detailed sheet formatting
        detailed_sheet = workbook['Detailed Attendance']
        for column in detailed_sheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 20)
            detailed_sheet.column_dimensions[column_letter].width = adjusted_width
        
        # Summary sheet formatting
        summary_sheet = workbook['Student Summary']
        for column in summary_sheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 25)
            summary_sheet.column_dimensions[column_letter].width = adjusted_width
    
    return filename

