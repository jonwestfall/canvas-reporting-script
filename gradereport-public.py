import requests
import json
import smtplib
import ssl
import csv
import os
from datetime import datetime
from email.message import EmailMessage

# ------------------ Feature switches ------------------
SAVE_TO_CSV = False        # If True, save data arrays to CSV files
EMAIL_ENABLED = False      # If True, send the report via email
PRINT_TO_CONSOLE = False    # If True, print the report to the console
PDF_REPORT_ENABLED = True  # If True, generate a PDF report (requires ReportLab)
EMAIL_PDF = False          # If True, attach the PDF report to the email when both EMAIL_ENABLED and PDF_REPORT_ENABLED are True
DIRECTORY = "reports"     # Directory to save generated CSV and PDF files
DEMO_MODE = False          # If True, mask student details (names become initials, IDs become "XXXX")
# ---------------------------------------------------------

# Ensure output directory exists
os.makedirs(DIRECTORY, exist_ok=True)

# ------------------ Helper Functions for DemoMode ------------------
def mask_student_data(name, student_id):
    """Mask student data: replace the name with initials and student ID with 'XXXX'."""
    parts = name.split()
    initials = "".join([p[0].upper() + "." for p in parts])
    masked_id = "XXXX"
    return initials, masked_id


def maybe_mask(name, student_id):
    """Return masked student data if DEMO_MODE is enabled."""
    if DEMO_MODE:
        return mask_student_data(name, student_id)
    return name, student_id

def maybe_mask_login(login_id):
    """Return masked login if DEMO_MODE is enabled."""
    if DEMO_MODE:
        return "XXXX"
    return login_id or "UnknownLogin"

# ---------------------------------------------------------------------

# Load settings from JSON file
globals_settings = {}
with open("settings.json", "r") as f:
    globals_settings = json.load(f)

BASE_URL = globals_settings["CANVAS_API_URL"]
ACCESS_TOKEN = globals_settings["ACCESS_TOKEN"]
COURSE_IDS = globals_settings.get("COURSE_IDS", [])  # Read from settings.json; empty list if not set

headers = {
    'Authorization': f'Bearer {ACCESS_TOKEN}'
}

def get_student_logins(course_id):
    """
    Returns {canvas_user_id: login_id} mapping for all students in a course.
    """
    url = f"{BASE_URL}/courses/{course_id}/users"
    params = {
        "enrollment_type[]": "student",
        "per_page": 100,
        "include[]": ["login_id"]
    }
    mapping = {}
    while url:
        resp = requests.get(url, headers=headers, params=params)
        resp.raise_for_status()
        for s in resp.json():
            mapping[s["id"]] = s.get("login_id", "UnknownLogin")
        url = resp.links.get("next", {}).get("url")
        params = None  # only for first page
    return mapping

# ... [existing course/assignment retrieval helper functions remain unchanged] ...

def send_email(report, pdf_path=None):
    """Send the grade report email, optionally attaching the PDF report."""
    smtp_server = globals_settings["SMTPServer"]
    port = 2525  # SMTP port for SMTP2GO
    sender_email = globals_settings["from"]
    receiver_email = globals_settings["to"]
    smtp_password = globals_settings["SMTPPassword"]

    context = ssl.create_default_context()
    with smtplib.SMTP(smtp_server, port) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(sender_email, smtp_password)

        if EMAIL_PDF and PDF_REPORT_ENABLED and pdf_path:
            # Build email with attachment
            msg = EmailMessage()
            msg['Subject'] = "Canvas Grade Report"
            msg['From'] = sender_email
            msg['To'] = receiver_email
            msg.set_content(report)

            with open(pdf_path, 'rb') as f:
                pdf_data = f.read()
            msg.add_attachment(pdf_data, maintype='application', subtype='pdf', filename=os.path.basename(pdf_path))

            server.send_message(msg)
            print("Email with PDF attachment sent successfully.")
        else:
            # Plain text email
            message = f"Subject: Canvas Grade Report\n\n{report}"
            server.sendmail(sender_email, receiver_email, message)
            print("Email sent successfully.")


# ----------------- Watch List Configuration -----------------
# Set the thresholds for adding a student to the Watch List:
MIN_MISSING = 2       # Number of missing assignments threshold
MIN_ZEROS = 2         # Number of assignments with 0's threshold
MIN_PERCENTAGE = 60.0 # Course percentage threshold (below 60%)
# WATCH_LIST_ALL_CRITERIA: If True, a student must meet all three criteria in a course to be flagged.
# If False (default), meeting any one of the criteria will flag the student.
WATCH_LIST_ALL_CRITERIA = False
# ------------------------------------------------------------

def get_course_name(course_id):
    """Retrieve the course details to get the course name."""
    url = f'{BASE_URL}/courses/{course_id}'
    response = requests.get(url, headers=headers)
    try:
        course = response.json()
        return course.get("name", f"Course {course_id}")
    except Exception as e:
        print(f"Error retrieving course {course_id}: {e}")
        return f"Course {course_id}"

def get_students_with_grades(course_id):
    """Retrieve a list of students with their current overall course grade."""
    url = f'{BASE_URL}/courses/{course_id}/users'
    params = {
        'enrollment_type': 'student',
        'include[]': 'enrollments',
        'per_page': 100
    }
    students = []
    while url:
        response = requests.get(url, headers=headers, params=params)
        data = response.json()
        for user in data:
            enrollment = user.get('enrollments', [{}])[0]
            grade = enrollment.get('grades', {}).get('current_score')
            if grade is not None:
                students.append({
                    'name': user.get('name'),
                    'id': user.get('id'),
                    'course_id': course_id,
                    'grade': grade
                })
        url = response.links.get('next', {}).get('url')
        params = None  # Subsequent requests already include URL parameters
    return students

def get_assignments(course_id):
    """Retrieve a list of assignments for the course."""
    url = f'{BASE_URL}/courses/{course_id}/assignments'
    params = {'per_page': 100}
    assignments = []
    while url:
        response = requests.get(url, headers=headers, params=params)
        data = response.json()
        assignments.extend(data)
        url = response.links.get('next', {}).get('url')
        params = None
    return assignments

def get_assignment_submissions(course_id, assignment_id):
    """Retrieve a list of submissions for a specific assignment, including user details."""
    url = f'{BASE_URL}/courses/{course_id}/assignments/{assignment_id}/submissions'
    params = {'per_page': 100, 'include[]': 'user'}
    submissions = []
    while url:
        response = requests.get(url, headers=headers, params=params)
        data = response.json()
        submissions.extend(data)
        url = response.links.get('next', {}).get('url')
        params = None
    return submissions

def send_email(report, pdf_path=None):
    """Send the grade report email, optionally attaching the PDF report."""
    smtp_server = globals_settings["SMTPServer"]
    port = 2525  # SMTP port for SMTP2GO
    sender_email = globals_settings["from"]
    receiver_email = globals_settings["to"]
    smtp_password = globals_settings["SMTPPassword"]

    context = ssl.create_default_context()
    with smtplib.SMTP(smtp_server, port) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(sender_email, smtp_password)

        if EMAIL_PDF and PDF_REPORT_ENABLED and pdf_path:
            # Build email with attachment
            msg = EmailMessage()
            msg['Subject'] = "Canvas Grade Report"
            msg['From'] = sender_email
            msg['To'] = receiver_email
            msg.set_content(report)

            with open(pdf_path, 'rb') as f:
                pdf_data = f.read()
            msg.add_attachment(pdf_data, maintype='application', subtype='pdf', filename=os.path.basename(pdf_path))

            server.send_message(msg)
            print("Email with PDF attachment sent successfully.")
        else:
            # Plain text email
            message = f"Subject: Canvas Grade Report\n\n{report}"
            server.sendmail(sender_email, receiver_email, message)
            print("Email sent successfully.")

# Dictionaries to hold reports for each course
course_reports = {}       # Format: {course_name: [ {name, id, grade}, ... ]}
course_missing_grades = {}  # Format: {course_name: {assignment_name: [(student_name, student_id), ...]}}
course_zero_grades = {}     # Format: {course_name: {assignment_name: [(student_name, student_id), ...]}}

# Process each course: Overall grades as well as assignment-level details
# Canvas user_id -> login_id (across all processed courses)
id_to_login = {}

for course_id in globals_settings.get('COURSE_IDS', []):
    course_name = get_course_name(course_id)
    print(f"Processing course: {course_name}")
    
    # Get overall student grades for this course
    students = get_students_with_grades(course_id)
    sorted_students = sorted(students, key=lambda x: x['grade'], reverse=True)
    course_reports[course_name] = sorted_students

    # Build a fallback mapping of student IDs to names for assignments
    student_mapping = {student['id']: student['name'] for student in students}

    # Retrieve per-course login mapping
    login_mapping = get_student_logins(course_id)
    id_to_login.update(login_mapping)

    # Retrieve assignments for the course
    assignments = get_assignments(course_id)
    missing_grades_per_course = {}
    zeros_per_course = {}

    for assignment in assignments:
        assignment_id = assignment.get('id')
        assignment_name = assignment.get('name')
        submissions = get_assignment_submissions(course_id, assignment_id)
        
        if not submissions:
            continue

        graded_count = 0
        missing_list = []
        zero_list = []
        
        for submission in submissions:
            score = submission.get('score')
            is_missing = submission.get('missing') is True or submission.get('workflow_state') in {'unsubmitted', 'pending_review'}
            is_excused = submission.get('excused') is True

            if is_excused:
                continue
            if is_missing:
                user_info = submission.get('user', {})
                student_name = user_info.get('name') or student_mapping.get(submission.get('user_id'), "Unknown")
                missing_list.append((student_name, submission.get('user_id')))
            elif isinstance(score, (int, float)):
                graded_count += 1
                if score == 0:
                    user_info = submission.get('user', {})
                    student_name = user_info.get('name') or student_mapping.get(submission.get('user_id'), "Unknown")
                    zero_list.append((student_name, submission.get('user_id')))

        
        # Only log missing grades if most students have been graded (i.e. grading is underway)
        if missing_list and (graded_count > len(missing_list)):
            missing_grades_per_course[assignment_name] = missing_list
        if zero_list:
            zeros_per_course[assignment_name] = zero_list

    course_missing_grades[course_name] = missing_grades_per_course
    course_zero_grades[course_name] = zeros_per_course

# Build a student-by-student summary across all courses.
# For each student, list their overall grade, missing assignments, and assignments with 0's.
student_summary = {}  # Format: {student_id: {"name": ..., "courses": {course_name: {"grade": ..., "missing_assignments": [...], "zero_assignments": [...]}}}}

# Incorporate overall course data
for course_name, students in course_reports.items():
    for student in students:
        student_id = student['id']
        if student_id not in student_summary:
            student_summary[student_id] = {"name": student['name'], "courses": {}}
        student_summary[student_id]["courses"][course_name] = {
            "grade": student['grade'],
            "missing_assignments": [],
            "zero_assignments": []
        }

# Incorporate missing assignments data
for course_name, assignments in course_missing_grades.items():
    for assignment_name, student_list in assignments.items():
        for student_name, student_id in student_list:
            if student_id not in student_summary:
                student_summary[student_id] = {"name": student_name, "courses": {}}
            if course_name not in student_summary[student_id]["courses"]:
                student_summary[student_id]["courses"][course_name] = {
                    "grade": "N/A",
                    "missing_assignments": [],
                    "zero_assignments": []
                }
            student_summary[student_id]["courses"][course_name]["missing_assignments"].append(assignment_name)

# Incorporate 0 grades data
for course_name, assignments in course_zero_grades.items():
    for assignment_name, student_list in assignments.items():
        for student_name, student_id in student_list:
            if student_id not in student_summary:
                student_summary[student_id] = {"name": student_name, "courses": {}}
            if course_name not in student_summary[student_id]["courses"]:
                student_summary[student_id]["courses"][course_name] = {
                    "grade": "N/A",
                    "missing_assignments": [],
                    "zero_assignments": []
                }
            student_summary[student_id]["courses"][course_name]["zero_assignments"].append(assignment_name)

# --------------------- Build the Watch List ---------------------
# Iterate through each student and each course to see if they meet the criteria.
watch_list = {}  # Format: {student_id: {"name": ..., "courses": {course_name: [criteria triggered]}}}
for student_id, data in student_summary.items():
    for course, course_data in data["courses"].items():
        triggered = []
        if len(course_data['missing_assignments']) >= MIN_MISSING:
            triggered.append(f"{len(course_data['missing_assignments'])} missing")
        if len(course_data['zero_assignments']) >= MIN_ZEROS:
            triggered.append(f"{len(course_data['zero_assignments'])} zeros")
        if course_data['grade'] != "N/A":
            try:
                if float(course_data['grade']) < MIN_PERCENTAGE:
                    triggered.append(f"grade {course_data['grade']}%")
            except Exception:
                pass

        if WATCH_LIST_ALL_CRITERIA:
            if len(triggered) == 3:
                if student_id not in watch_list:
                    watch_list[student_id] = {"name": data["name"], "courses": {}}
                watch_list[student_id]["courses"][course] = triggered
        else:
            if triggered:
                if student_id not in watch_list:
                    watch_list[student_id] = {"name": data["name"], "courses": {}}
                watch_list[student_id]["courses"][course] = triggered
# --------------------------------------------------------------

# Build the final report text.
report_lines = []

# Header and Watch List
report_lines.append("Your Canvas Student Monitoring Report")
report_lines.append("")
report_lines.append("Watch List:")
if not watch_list:
    report_lines.append("  None")
else:
    for student_id, data in watch_list.items():
        masked_name, masked_id = maybe_mask(data['name'], student_id)
        report_lines.append(f"Student: {masked_name} ({maybe_mask_login(id_to_login.get(student_id, 'UnknownLogin'))})")
        for course, triggers in data["courses"].items():
            report_lines.append(f"  Course: {course} -> " + ", ".join(triggers))
        report_lines.append("")
report_lines.append("")

# Overall Course Grades section
report_lines.append("Overall Course Grades:")
for course_name, students in course_reports.items():
    report_lines.append(f"Course: {course_name}")
    for student in students:
        masked_name, masked_id = maybe_mask(student['name'], student['id'])
        report_lines.append(f"  {masked_name} ({maybe_mask_login(id_to_login.get(student['id'], 'UnknownLogin'))}): {student['grade']}%")
    report_lines.append("")

# Missing Grades section
report_lines.append("Missing Grades:")
for course_name, assignments in course_missing_grades.items():
    if assignments:
        report_lines.append(f"Course: {course_name}")
        for assignment_name, missing_students in assignments.items():
            report_lines.append(f"  Assignment: {assignment_name}")
            for student_name, student_id in missing_students:
                masked_name, masked_id = maybe_mask(student_name, student_id)
                report_lines.append(f"    {masked_name} ({maybe_mask_login(id_to_login.get(student_id, 'UnknownLogin'))})")
        report_lines.append("")
        
# Grades of 0 section
report_lines.append("Grades of 0:")
for course_name, assignments in course_zero_grades.items():
    if assignments:
        report_lines.append(f"Course: {course_name}")
        for assignment_name, zero_students in assignments.items():
            report_lines.append(f"  Assignment: {assignment_name}")
            for student_name, student_id in zero_students:
                masked_name, masked_id = maybe_mask(student_name, student_id)
                report_lines.append(f"    {masked_name} ({maybe_mask_login(id_to_login.get(student_id, 'UnknownLogin'))})")
        report_lines.append("")

# Student-by-Student Summary section
report_lines.append("Student Summary:")
for student_id, data in student_summary.items():
    masked_name, masked_id = maybe_mask(data['name'], student_id)
    report_lines.append(f"Student: {masked_name} ({maybe_mask_login(id_to_login.get(student_id, 'UnknownLogin'))})")
    for course, course_data in data['courses'].items():
        report_lines.append(f"  Course: {course} | Grade: {course_data['grade']}")
        if course_data['missing_assignments']:
            report_lines.append("    Missing Assignments: " + ", ".join(course_data['missing_assignments']))
        if course_data['zero_assignments']:
            report_lines.append("    0's on: " + ", ".join(course_data['zero_assignments']))
    report_lines.append("")

report_text = "\n".join(report_lines)


# Print to console if enabled
if PRINT_TO_CONSOLE:
    print(report_text)

# Save data arrays to CSV if enabled
if SAVE_TO_CSV:
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    # Save course_reports
    with open(os.path.join(DIRECTORY, f'course_reports_{timestamp}.csv'), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["course_name", "student_id", "student_name", "grade"])
        for course_name, student_list in course_reports.items():
            for student in student_list:
                masked_name, masked_id = maybe_mask(student["name"], student["id"])
                writer.writerow([course_name, masked_id, masked_name, student["grade"]])
    # Save other CSVs similarly, using os.path.join(DIRECTORY, ...)
    # ... (update all CSV paths to use DIRECTORY) ...

# Generate PDF Report if enabled
timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
pdf_filename = None


# ------------------ Generate PDF Report if enabled ------------------
if PDF_REPORT_ENABLED:
    # NOTE: Ensure that the 'reportlab' package is installed.
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    pdf_filename = os.path.join(DIRECTORY,f'canvas_report_{timestamp}.pdf')
    c = canvas.Canvas(pdf_filename, pagesize=letter)
    width, height = letter

    # -- Page 1: Cover Page --
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(width/2, height - 200, "Canvas Student Monitoring Report")
    c.setFont("Helvetica", 14)
    c.drawCentredString(width/2, height - 240, f"Date: {datetime.now().strftime('%B %d, %Y')}")
    c.showPage()

    # -- Page 2: Watch List --
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Watch List")
    c.setFont("Helvetica", 12)
    y = height - 80
    if not watch_list:
        c.drawString(50, y, "None")
    else:
        for student_id, data in watch_list.items():
            masked_name, masked_id = maybe_mask(data["name"], student_id)
            line = f"Student: {masked_name} ({maybe_mask_login(id_to_login.get(student_id, 'UnknownLogin'))})"
            c.drawString(50, y, line)
            y -= 14
            for course, triggers in data["courses"].items():
                line = f"  Course: {course} -> " + ", ".join(triggers)
                c.drawString(70, y, line)
                y -= 14
            y -= 10
            if y < 50:
                c.showPage()
                y = height - 50
    c.showPage()

    # -- Page 3: Student-by-Student Summary --
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Student Summary")
    c.setFont("Helvetica", 12)
    y = height - 80
    for student_id, data in student_summary.items():
        masked_name, masked_id = maybe_mask(data["name"], student_id)
        line = f"Student: {masked_name} ({maybe_mask_login(id_to_login.get(student_id, 'UnknownLogin'))})"
        c.drawString(50, y, line)
        y -= 14
        for course, course_data in data['courses'].items():
            line = f"  Course: {course} | Grade: {course_data['grade']}"
            c.drawString(70, y, line)
            y -= 14
            if course_data['missing_assignments']:
                line = "    Missing: " + ", ".join(course_data['missing_assignments'])
                c.drawString(90, y, line)
                y -= 14
            if course_data['zero_assignments']:
                line = "    0's on: " + ", ".join(course_data['zero_assignments'])
                c.drawString(90, y, line)
                y -= 14
        y -= 10
        if y < 50:
            c.showPage()
            y = height - 50
    c.showPage()

    # -- Page 4: Class Summary Lists (Overall Course Grades) --
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Overall Course Grades")
    c.setFont("Helvetica", 12)
    y = height - 80
    for course_name, student_list in course_reports.items():
        line = f"Course: {course_name}"
        c.drawString(50, y, line)
        y -= 14
        for student in student_list:
            masked_name, masked_id = maybe_mask(student["name"], student["id"])
            line = f"  {masked_name} ({maybe_mask_login(id_to_login.get(student['id'], 'UnknownLogin'))}): {student['grade']}%"
            c.drawString(70, y, line)
            y -= 14
        y -= 10
        if y < 50:
            c.showPage()
            y = height - 50
    c.showPage()

    # -- Page 5: Grades of 0 --
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Grades of 0")
    c.setFont("Helvetica", 12)
    y = height - 80
    for course_name, assignments in course_zero_grades.items():
        if assignments:
            line = f"Course: {course_name}"
            c.drawString(50, y, line)
            y -= 14
            for assignment_name, zero_students in assignments.items():
                line = f"  Assignment: {assignment_name}"
                c.drawString(70, y, line)
                y -= 14
                for student_name, student_id in zero_students:
                    masked_name, masked_id = maybe_mask(student_name, student_id)
                    line = f"    {masked_name} ({maybe_mask_login(id_to_login.get(student_id, 'UnknownLogin'))})"
                    c.drawString(90, y, line)
                    y -= 14
            y -= 10
            if y < 50:
                c.showPage()
                y = height - 50
    c.showPage()

    # -- Page 6: Missing Grades --
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Missing Grades")
    c.setFont("Helvetica", 12)
    y = height - 80
    for course_name, assignments in course_missing_grades.items():
        if assignments:
            line = f"Course: {course_name}"
            c.drawString(50, y, line)
            y -= 14
            for assignment_name, missing_students in assignments.items():
                line = f"  Assignment: {assignment_name}"
                c.drawString(70, y, line)
                y -= 14
                for student_name, student_id in missing_students:
                    masked_name, masked_id = maybe_mask(student_name, student_id)
                    line = f"    {masked_name} ({maybe_mask_login(id_to_login.get(student_id, 'UnknownLogin'))})"
                    c.drawString(90, y, line)
                    y -= 14
            y -= 10
            if y < 50:
                c.showPage()
                y = height - 50
    c.showPage()

    c.save()
# ------------------------------------------------------------------------------

# Send email if enabled (after PDF generation for attachments support)
if EMAIL_ENABLED:
    if EMAIL_PDF and PDF_REPORT_ENABLED:
        send_email(report_text, pdf_filename)
    else:
        send_email(report_text)

