"""
emails.py - Email notification system for EduLMS.

All email sending functions are centralized here.
Uses Django's built-in email backend (configurable in settings.py).

Notifications sent:
1.  Welcome email           → Student after registration
2.  Teacher account created → Teacher when admin creates their account
3.  Enrollment confirmation → Student when they enroll in a course
4.  New enrollment alert    → Teacher when a student enrolls in their course
5.  New lesson published    → All enrolled students when teacher adds a lesson
6.  New assignment created  → All enrolled students when teacher adds assignment
7.  Assignment due reminder → Student (can be triggered manually or via cron)
8.  Submission received     → Teacher when a student submits an assignment
9.  Grade posted            → Student when teacher grades their submission
10. Account activated       → User when admin activates their account
11. Account deactivated     → User when admin deactivates their account
"""

from django.core.mail import send_mail, send_mass_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
import logging

# Logger for email errors (won't crash the app if email fails)
logger = logging.getLogger(__name__)


def send_email_notification(subject, template_name, context, recipient_list):
    """
    Central helper function to send an HTML email.
    Falls back gracefully if email sending fails.

    Args:
        subject (str): Email subject line
        template_name (str): Path to HTML email template
        context (dict): Variables to pass into the template
        recipient_list (list): List of email address strings
    """
    # Filter out empty email addresses
    recipient_list = [email for email in recipient_list if email and '@' in email]
    if not recipient_list:
        logger.warning(f"Email '{subject}' skipped — no valid recipients.")
        return False

    try:
        # Render HTML email body from template
        html_message = render_to_string(f'lms/emails/{template_name}', context)
        # Create plain-text fallback by stripping HTML tags
        plain_message = strip_tags(html_message)

        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            html_message=html_message,
            fail_silently=False,  # Log errors but don't crash views
        )
        logger.info(f"Email sent: '{subject}' → {recipient_list}")
        return True

    except Exception as e:
        # Log error but don't crash the user's request
        logger.error(f"Failed to send email '{subject}': {e}")
        return False


# ─────────────────────────────────────────────────────────
# 1. WELCOME EMAIL — sent to student after self-registration
# ─────────────────────────────────────────────────────────
def send_welcome_email(user):
    """Send a welcome email to a newly registered student."""
    send_email_notification(
        subject="🎓 Welcome to EduLMS!",
        template_name="welcome.html",
        context={
            'user': user,
            'site_name': 'EduLMS',
            'login_url': f"{settings.SITE_URL}/login/",
        },
        recipient_list=[user.email],
    )


# ─────────────────────────────────────────────────────────
# 2. TEACHER ACCOUNT CREATED — sent when admin creates teacher
# ─────────────────────────────────────────────────────────
def send_teacher_account_email(teacher, raw_password):
    """Send login credentials to a newly created teacher account."""
    send_email_notification(
        subject="👩‍🏫 Your EduLMS Teacher Account is Ready",
        template_name="teacher_account_created.html",
        context={
            'teacher': teacher,
            'raw_password': raw_password,
            'site_name': 'EduLMS',
            'login_url': f"{settings.SITE_URL}/login/",
        },
        recipient_list=[teacher.email],
    )


# ─────────────────────────────────────────────────────────
# 3. ENROLLMENT CONFIRMATION — sent to student on enroll
# ─────────────────────────────────────────────────────────
def send_enrollment_confirmation(student, course):
    """Notify student that their enrollment was successful."""
    send_email_notification(
        subject=f"✅ Enrolled in: {course.title}",
        template_name="enrollment_confirmation.html",
        context={
            'student': student,
            'course': course,
            'site_name': 'EduLMS',
            'course_url': f"{settings.SITE_URL}/student/course/{course.id}/",
        },
        recipient_list=[student.email],
    )


# ─────────────────────────────────────────────────────────
# 4. NEW STUDENT ENROLLED — sent to teacher
# ─────────────────────────────────────────────────────────
def send_new_enrollment_to_teacher(student, course):
    """Notify teacher that a new student enrolled in their course."""
    send_email_notification(
        subject=f"🎉 New Student Enrolled: {course.title}",
        template_name="new_enrollment_teacher.html",
        context={
            'teacher': course.teacher,
            'student': student,
            'course': course,
            'site_name': 'EduLMS',
            'course_url': f"{settings.SITE_URL}/teacher/course/{course.id}/",
        },
        recipient_list=[course.teacher.email],
    )


# ─────────────────────────────────────────────────────────
# 5. NEW LESSON PUBLISHED — sent to all enrolled students
# ─────────────────────────────────────────────────────────
def send_new_lesson_notification(lesson):
    """Notify all enrolled students when a new lesson is added."""
    from .models import Enrollment  # Import here to avoid circular imports

    enrollments = Enrollment.objects.filter(
        course=lesson.course
    ).select_related('student')

    recipient_emails = [
        e.student.email for e in enrollments if e.student.email
    ]

    if recipient_emails:
        send_email_notification(
            subject=f"📖 New Lesson: {lesson.title} — {lesson.course.title}",
            template_name="new_lesson.html",
            context={
                'lesson': lesson,
                'course': lesson.course,
                'site_name': 'EduLMS',
                'lesson_url': f"{settings.SITE_URL}/student/lesson/{lesson.id}/",
            },
            recipient_list=recipient_emails,
        )


# ─────────────────────────────────────────────────────────
# 6. NEW ASSIGNMENT CREATED — sent to all enrolled students
# ─────────────────────────────────────────────────────────
def send_new_assignment_notification(assignment):
    """Notify all enrolled students when a new assignment is posted."""
    from .models import Enrollment

    enrollments = Enrollment.objects.filter(
        course=assignment.course
    ).select_related('student')

    recipient_emails = [
        e.student.email for e in enrollments if e.student.email
    ]

    if recipient_emails:
        send_email_notification(
            subject=f"📝 New Assignment: {assignment.title} — {assignment.course.title}",
            template_name="new_assignment.html",
            context={
                'assignment': assignment,
                'course': assignment.course,
                'site_name': 'EduLMS',
                'submit_url': f"{settings.SITE_URL}/student/submit/{assignment.id}/",
            },
            recipient_list=recipient_emails,
        )


# ─────────────────────────────────────────────────────────
# 7. SUBMISSION RECEIVED — sent to teacher
# ─────────────────────────────────────────────────────────
def send_submission_received_to_teacher(submission):
    """Notify teacher that a student has submitted an assignment."""
    teacher = submission.assignment.course.teacher
    send_email_notification(
        subject=f"📬 New Submission: {submission.assignment.title}",
        template_name="submission_received.html",
        context={
            'teacher': teacher,
            'submission': submission,
            'student': submission.student,
            'assignment': submission.assignment,
            'course': submission.assignment.course,
            'site_name': 'EduLMS',
            'submissions_url': f"{settings.SITE_URL}/teacher/assignment/{submission.assignment.id}/submissions/",
        },
        recipient_list=[teacher.email],
    )


# ─────────────────────────────────────────────────────────
# 8. GRADE POSTED — sent to student after grading
# ─────────────────────────────────────────────────────────
def send_grade_notification(submission):
    """Notify student that their assignment has been graded."""
    send_email_notification(
        subject=f"🏆 Your Grade is Ready: {submission.assignment.title}",
        template_name="grade_posted.html",
        context={
            'student': submission.student,
            'submission': submission,
            'assignment': submission.assignment,
            'course': submission.assignment.course,
            'site_name': 'EduLMS',
            'grades_url': f"{settings.SITE_URL}/student/grades/",
            'percentage': round((submission.marks / submission.assignment.max_marks) * 100, 1) if submission.marks else 0,
        },
        recipient_list=[submission.student.email],
    )


# ─────────────────────────────────────────────────────────
# 9. ACCOUNT STATUS CHANGED — sent to user by admin
# ─────────────────────────────────────────────────────────
def send_account_status_email(user, is_active):
    """Notify user when their account is activated or deactivated."""
    if is_active:
        subject = "✅ Your EduLMS Account Has Been Activated"
        template = "account_activated.html"
    else:
        subject = "⛔ Your EduLMS Account Has Been Deactivated"
        template = "account_deactivated.html"

    send_email_notification(
        subject=subject,
        template_name=template,
        context={
            'user': user,
            'site_name': 'EduLMS',
            'login_url': f"{settings.SITE_URL}/login/",
        },
        recipient_list=[user.email],
    )
