# config.py - settings you can change without touching other files.

APP_NAME = "Student Assistance System"

# Shown on the login screen under "Forgot your password?"
SUPPORT_EMAIL = "bubtstudentassitance@gmail.com"

# Grading system (4.00 scale). Edit this dictionary to match your university.
GRADE_POINTS = {
    "A+": 4.00, "A": 3.75, "A-": 3.50,
    "B+": 3.25, "B": 3.00, "B-": 2.75,
    "C+": 2.50, "C": 2.25, "D": 2.00, "F": 0.00,
}
MAX_GPA = 4.0

LOW_ATTENDANCE_LIMIT = 75     # percent; below this we show a warning
MAX_FILE_SIZE_MB = 5          # upload limit (online TiDB allows ~6 MB per row; raise it if you host MySQL yourself)
ALLOWED_FILE_TYPES = (".pdf", ".docx", ".zip")

MATERIAL_CATEGORIES = ["Lecture Note", "Assignment", "Question Bank", "Book", "Other"]
EXAM_TYPES = ["Quiz", "Mid Term", "Final", "Lab", "Viva"]
POST_TYPES = ["Alumni Post", "Teacher Post", "Job Circular", "Internship"]

# Used in registration and profile (edit this list for your university)
DEPARTMENTS = ["CSE", "EEE", "BBA", "Economics", "English", "Law",
               "Pharmacy", "Architecture", "Civil Engineering", "Other"]

REPORT_REASONS = ["Spam", "Wrong or useless content", "Copyright problem", "Inappropriate", "Other"]

# Make the whole interface bigger or smaller (1.0 = normal, 1.15 = a bit bigger, 1.3 = large)
UI_SCALE = 1.15
