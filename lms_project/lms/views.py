"""
views.py - All views for the LMS application.

Organized by sections:
1. Authentication (register, login, logout)
2. Dashboard (role-based redirect)
3. Student views
4. Teacher views
5. Admin views

Role protection is done with decorators defined below.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden, FileResponse
from django.db.models import Count
from functools import wraps
import os

from .models import User, Profile, Course, Enrollment, Lesson, Assignment, Submission
from .forms import (
    StudentRegistrationForm, ProfileForm, CourseForm, LessonForm,
    AssignmentForm, SubmissionForm, GradeForm, AddTeacherForm
)
from .emails import (
    send_welcome_email,
    send_teacher_account_email,
    send_enrollment_confirmation,
    send_new_enrollment_to_teacher,
    send_new_lesson_notification,
    send_new_assignment_notification,
    send_submission_received_to_teacher,
    send_grade_notification,
    send_account_status_email,
)


# ═══════════════════════════════════════════════
# ROLE-BASED DECORATORS
# ═══════════════════════════════════════════════

def student_required(view_func):
    """Decorator: only allows students to access the view."""
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'student':
            messages.error(request, "Access denied. Students only.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def teacher_required(view_func):
    """Decorator: only allows teachers to access the view."""
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'teacher':
            messages.error(request, "Access denied. Teachers only.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def admin_required(view_func):
    """Decorator: only allows admins to access the view."""
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'admin':
            messages.error(request, "Access denied. Admins only.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


# ═══════════════════════════════════════════════
# AUTHENTICATION VIEWS
# ═══════════════════════════════════════════════

def register_view(request):
    """Student self-registration page."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create a blank profile for the new user
            Profile.objects.create(user=user)
            login(request, user)
            # Send welcome email to new student
            send_welcome_email(user)
            messages.success(request, f"Welcome, {user.first_name}! Your account has been created.")
            return redirect('dashboard')
    else:
        form = StudentRegistrationForm()

    return render(request, 'lms/register.html', {'form': form})


def login_view(request):
    """Login page for all roles (student, teacher, admin)."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'lms/login.html')


@login_required
def logout_view(request):
    """Log out and redirect to login page."""
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect('login')


@login_required
def dashboard_view(request):
    """
    Central dashboard — redirects user to the correct dashboard
    based on their role.
    """
    role = request.user.role
    if role == 'student':
        return redirect('student_dashboard')
    elif role == 'teacher':
        return redirect('teacher_dashboard')
    elif role == 'admin':
        return redirect('admin_dashboard')
    else:
        return redirect('login')


# ═══════════════════════════════════════════════
# STUDENT VIEWS
# ═══════════════════════════════════════════════

@student_required
def student_dashboard(request):
    """Student home: shows enrolled courses and pending assignments."""
    enrollments = Enrollment.objects.filter(student=request.user).select_related('course')
    enrolled_courses = [e.course for e in enrollments]

    # Get assignments for enrolled courses
    pending_assignments = Assignment.objects.filter(
        course__in=enrolled_courses
    ).exclude(
        submissions__student=request.user  # Exclude already submitted
    ).order_by('due_date')

    context = {
        'enrollments': enrollments,
        'pending_assignments': pending_assignments[:5],  # Show latest 5
        'enrolled_count': len(enrolled_courses),
    }
    return render(request, 'lms/student/dashboard.html', context)


@student_required
def course_list(request):
    """Show all active courses available for enrollment."""
    # Get all active courses
    all_courses = Course.objects.filter(is_active=True).select_related('teacher')

    # Get courses the student is already enrolled in
    enrolled_ids = Enrollment.objects.filter(
        student=request.user
    ).values_list('course_id', flat=True)

    context = {
        'courses': all_courses,
        'enrolled_ids': list(enrolled_ids),
    }
    return render(request, 'lms/student/course_list.html', context)


@student_required
def enroll_course(request, course_id):
    """Enroll the current student in a course."""
    course = get_object_or_404(Course, id=course_id, is_active=True)

    # Check if already enrolled
    if Enrollment.objects.filter(student=request.user, course=course).exists():
        messages.warning(request, f"You are already enrolled in '{course.title}'.")
    else:
        Enrollment.objects.create(student=request.user, course=course)
        # Send confirmation to student and alert to teacher
        send_enrollment_confirmation(request.user, course)
        send_new_enrollment_to_teacher(request.user, course)
        messages.success(request, f"Successfully enrolled in '{course.title}'!")

    return redirect('course_list')


@student_required
def my_courses(request):
    """Show courses the student is enrolled in."""
    enrollments = Enrollment.objects.filter(
        student=request.user
    ).select_related('course__teacher')
    return render(request, 'lms/student/my_courses.html', {'enrollments': enrollments})


@student_required
def course_detail_student(request, course_id):
    """Show lessons and assignments for a course the student is enrolled in."""
    course = get_object_or_404(Course, id=course_id)

    # Verify enrollment
    if not Enrollment.objects.filter(student=request.user, course=course).exists():
        messages.error(request, "You are not enrolled in this course.")
        return redirect('course_list')

    lessons = course.lessons.all()
    assignments = course.assignments.all()

    # Check which assignments have been submitted
    submitted_ids = Submission.objects.filter(
        student=request.user,
        assignment__course=course
    ).values_list('assignment_id', flat=True)

    context = {
        'course': course,
        'lessons': lessons,
        'assignments': assignments,
        'submitted_ids': list(submitted_ids),
    }
    return render(request, 'lms/student/course_detail.html', context)


@student_required
def lesson_detail(request, lesson_id):
    """View a single lesson."""
    lesson = get_object_or_404(Lesson, id=lesson_id)

    # Make sure student is enrolled in the course
    if not Enrollment.objects.filter(student=request.user, course=lesson.course).exists():
        messages.error(request, "You are not enrolled in this course.")
        return redirect('course_list')

    return render(request, 'lms/student/lesson_detail.html', {'lesson': lesson})


@student_required
def submit_assignment(request, assignment_id):
    """Allow student to submit a file for an assignment."""
    assignment = get_object_or_404(Assignment, id=assignment_id)

    # Verify enrollment
    if not Enrollment.objects.filter(student=request.user, course=assignment.course).exists():
        messages.error(request, "You are not enrolled in this course.")
        return redirect('course_list')

    # Check for existing submission
    existing = Submission.objects.filter(student=request.user, assignment=assignment).first()
    if existing:
        messages.warning(request, "You have already submitted this assignment.")
        return redirect('course_detail_student', course_id=assignment.course.id)

    if request.method == 'POST':
        form = SubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.student = request.user
            submission.assignment = assignment
            submission.save()
            # Notify teacher that a submission was received
            send_submission_received_to_teacher(submission)
            messages.success(request, "Assignment submitted successfully!")
            return redirect('course_detail_student', course_id=assignment.course.id)
    else:
        form = SubmissionForm()

    return render(request, 'lms/student/submit_assignment.html', {
        'form': form,
        'assignment': assignment
    })


@student_required
def my_grades(request):
    """Show all graded submissions for the current student."""
    submissions = Submission.objects.filter(
        student=request.user,
        is_graded=True
    ).select_related('assignment__course')
    return render(request, 'lms/student/grades.html', {'submissions': submissions})


@login_required
def edit_profile(request):
    """Edit user profile (bio, image). Available to all roles."""
    # Get or create profile
    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            # Update User model fields
            request.user.first_name = form.cleaned_data.get('first_name', '')
            request.user.last_name = form.cleaned_data.get('last_name', '')
            request.user.email = form.cleaned_data.get('email', '')
            request.user.save()
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('edit_profile')
    else:
        # Pre-fill user fields
        form = ProfileForm(instance=profile, initial={
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        })

    return render(request, 'lms/profile.html', {'form': form})


# ═══════════════════════════════════════════════
# TEACHER VIEWS
# ═══════════════════════════════════════════════

@teacher_required
def teacher_dashboard(request):
    """Teacher home: shows their courses and recent submissions."""
    courses = Course.objects.filter(teacher=request.user).annotate(
        student_count=Count('enrollments')
    )
    # Recent ungraded submissions
    recent_submissions = Submission.objects.filter(
        assignment__course__teacher=request.user,
        is_graded=False
    ).select_related('student', 'assignment__course').order_by('-submitted_at')[:10]

    context = {
        'courses': courses,
        'recent_submissions': recent_submissions,
        'total_students': Enrollment.objects.filter(course__teacher=request.user).count(),
    }
    return render(request, 'lms/teacher/dashboard.html', context)


@teacher_required
def create_course(request):
    """Teacher creates a new course."""
    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save(commit=False)
            course.teacher = request.user  # Assign to logged-in teacher
            course.save()
            messages.success(request, f"Course '{course.title}' created!")
            return redirect('teacher_course_detail', course_id=course.id)
    else:
        form = CourseForm()
    return render(request, 'lms/teacher/course_form.html', {'form': form, 'action': 'Create'})


@teacher_required
def edit_course(request, course_id):
    """Teacher edits their course."""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == 'POST':
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, "Course updated!")
            return redirect('teacher_course_detail', course_id=course.id)
    else:
        form = CourseForm(instance=course)
    return render(request, 'lms/teacher/course_form.html', {'form': form, 'action': 'Edit', 'course': course})


@teacher_required
def delete_course(request, course_id):
    """Teacher deletes their course."""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == 'POST':
        course.delete()
        messages.success(request, "Course deleted.")
        return redirect('teacher_dashboard')
    return render(request, 'lms/teacher/confirm_delete.html', {'object': course, 'type': 'Course'})


@teacher_required
def teacher_course_detail(request, course_id):
    """Course management page for teachers."""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    lessons = course.lessons.all()
    assignments = course.assignments.all()
    enrollments = course.enrollments.select_related('student')

    context = {
        'course': course,
        'lessons': lessons,
        'assignments': assignments,
        'enrollments': enrollments,
    }
    return render(request, 'lms/teacher/course_detail.html', context)


@teacher_required
def add_lesson(request, course_id):
    """Add a lesson to a course."""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == 'POST':
        form = LessonForm(request.POST, request.FILES)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.course = course
            lesson.save()
            # Notify all enrolled students about the new lesson
            send_new_lesson_notification(lesson)
            messages.success(request, "Lesson added!")
            return redirect('teacher_course_detail', course_id=course.id)
    else:
        form = LessonForm()
    return render(request, 'lms/teacher/lesson_form.html', {'form': form, 'course': course, 'action': 'Add'})


@teacher_required
def edit_lesson(request, lesson_id):
    """Edit an existing lesson."""
    lesson = get_object_or_404(Lesson, id=lesson_id, course__teacher=request.user)
    if request.method == 'POST':
        form = LessonForm(request.POST, request.FILES, instance=lesson)
        if form.is_valid():
            form.save()
            messages.success(request, "Lesson updated!")
            return redirect('teacher_course_detail', course_id=lesson.course.id)
    else:
        form = LessonForm(instance=lesson)
    return render(request, 'lms/teacher/lesson_form.html', {'form': form, 'course': lesson.course, 'action': 'Edit'})


@teacher_required
def delete_lesson(request, lesson_id):
    """Delete a lesson."""
    lesson = get_object_or_404(Lesson, id=lesson_id, course__teacher=request.user)
    course_id = lesson.course.id
    if request.method == 'POST':
        lesson.delete()
        messages.success(request, "Lesson deleted.")
        return redirect('teacher_course_detail', course_id=course_id)
    return render(request, 'lms/teacher/confirm_delete.html', {'object': lesson, 'type': 'Lesson'})


@teacher_required
def add_assignment(request, course_id):
    """Create an assignment for a course."""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == 'POST':
        form = AssignmentForm(request.POST)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.course = course
            assignment.save()
            # Notify all enrolled students about the new assignment
            send_new_assignment_notification(assignment)
            messages.success(request, "Assignment created!")
            return redirect('teacher_course_detail', course_id=course.id)
    else:
        form = AssignmentForm()
    return render(request, 'lms/teacher/assignment_form.html', {'form': form, 'course': course, 'action': 'Add'})


@teacher_required
def edit_assignment(request, assignment_id):
    """Edit an assignment."""
    assignment = get_object_or_404(Assignment, id=assignment_id, course__teacher=request.user)
    if request.method == 'POST':
        form = AssignmentForm(request.POST, instance=assignment)
        if form.is_valid():
            form.save()
            messages.success(request, "Assignment updated!")
            return redirect('teacher_course_detail', course_id=assignment.course.id)
    else:
        form = AssignmentForm(instance=assignment)
    return render(request, 'lms/teacher/assignment_form.html', {
        'form': form, 'course': assignment.course, 'action': 'Edit'
    })


@teacher_required
def delete_assignment(request, assignment_id):
    """Delete an assignment."""
    assignment = get_object_or_404(Assignment, id=assignment_id, course__teacher=request.user)
    course_id = assignment.course.id
    if request.method == 'POST':
        assignment.delete()
        messages.success(request, "Assignment deleted.")
        return redirect('teacher_course_detail', course_id=course_id)
    return render(request, 'lms/teacher/confirm_delete.html', {'object': assignment, 'type': 'Assignment'})


@teacher_required
def view_submissions(request, assignment_id):
    """Teacher views all student submissions for an assignment."""
    assignment = get_object_or_404(Assignment, id=assignment_id, course__teacher=request.user)
    submissions = assignment.submissions.select_related('student')
    return render(request, 'lms/teacher/submissions.html', {
        'assignment': assignment,
        'submissions': submissions
    })


@teacher_required
def grade_submission(request, submission_id):
    """Teacher grades a specific submission."""
    submission = get_object_or_404(
        Submission, id=submission_id,
        assignment__course__teacher=request.user
    )
    if request.method == 'POST':
        form = GradeForm(request.POST, instance=submission)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.is_graded = True
            sub.save()
            # Notify student their work has been graded
            send_grade_notification(sub)
            messages.success(request, f"Marked {submission.student.username}'s submission.")
            return redirect('view_submissions', assignment_id=submission.assignment.id)
    else:
        form = GradeForm(instance=submission)
    return render(request, 'lms/teacher/grade_form.html', {'form': form, 'submission': submission})


# ═══════════════════════════════════════════════
# ADMIN VIEWS
# ═══════════════════════════════════════════════

@admin_required
def admin_dashboard(request):
    """Admin overview with system statistics."""
    context = {
        'total_students': User.objects.filter(role='student').count(),
        'total_teachers': User.objects.filter(role='teacher').count(),
        'total_courses': Course.objects.count(),
        'total_enrollments': Enrollment.objects.count(),
        'total_submissions': Submission.objects.count(),
        'recent_users': User.objects.order_by('-date_joined')[:5],
        'courses': Course.objects.select_related('teacher').annotate(
            student_count=Count('enrollments')
        ).order_by('-created_at')[:5],
    }
    return render(request, 'lms/admin/dashboard.html', context)


@admin_required
def admin_users(request):
    """Admin: view and manage all users."""
    role_filter = request.GET.get('role', '')
    users = User.objects.all().order_by('role', 'username')
    if role_filter:
        users = users.filter(role=role_filter)
    return render(request, 'lms/admin/users.html', {'users': users, 'role_filter': role_filter})


@admin_required
def admin_add_teacher(request):
    """Admin creates a new teacher account."""
    if request.method == 'POST':
        form = AddTeacherForm(request.POST)
        if form.is_valid():
            raw_password = form.cleaned_data['password1']
            teacher = form.save()
            Profile.objects.create(user=teacher)
            # Send login credentials to the new teacher
            send_teacher_account_email(teacher, raw_password)
            messages.success(request, f"Teacher '{teacher.username}' created!")
            return redirect('admin_users')
    else:
        form = AddTeacherForm()
    return render(request, 'lms/admin/add_teacher.html', {'form': form})


@admin_required
def admin_delete_user(request, user_id):
    """Admin deletes a user account."""
    user = get_object_or_404(User, id=user_id)
    if user.is_superuser:
        messages.error(request, "Cannot delete superuser.")
        return redirect('admin_users')
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f"User '{username}' deleted.")
        return redirect('admin_users')
    return render(request, 'lms/admin/confirm_delete_user.html', {'target_user': user})


@admin_required
def admin_courses(request):
    """Admin: view all courses."""
    courses = Course.objects.select_related('teacher').annotate(
        student_count=Count('enrollments')
    ).order_by('-created_at')
    return render(request, 'lms/admin/courses.html', {'courses': courses})


@admin_required
def admin_delete_course(request, course_id):
    """Admin deletes any course."""
    course = get_object_or_404(Course, id=course_id)
    if request.method == 'POST':
        course.delete()
        messages.success(request, f"Course '{course.title}' deleted.")
        return redirect('admin_courses')
    return render(request, 'lms/admin/confirm_delete_course.html', {'course': course})


@admin_required
def admin_toggle_user(request, user_id):
    """Admin activates or deactivates a user account."""
    user = get_object_or_404(User, id=user_id)
    if user.is_superuser:
        messages.error(request, "Cannot deactivate superuser.")
    else:
        user.is_active = not user.is_active
        user.save()
        status = "activated" if user.is_active else "deactivated"
        # Notify user about their account status change
        send_account_status_email(user, user.is_active)
        messages.success(request, f"User '{user.username}' has been {status}.")
    return redirect('admin_users')


# ═══════════════════════════════════════════════
# ADMIN EMAIL NOTIFICATION VIEWS
# ═══════════════════════════════════════════════

@admin_required
def admin_email_settings(request):
    """Admin page showing email config and all notification triggers."""
    from django.conf import settings as django_settings

    # Define all automated email triggers for the info table
    triggers = [
        {'icon': '🎉', 'event': 'Student Registration',      'recipient': 'Student',  'subject': 'Welcome to EduLMS!'},
        {'icon': '👩‍🏫', 'event': 'Teacher Account Created',   'recipient': 'Teacher',  'subject': 'Your Teacher Account is Ready'},
        {'icon': '✅', 'event': 'Course Enrollment',          'recipient': 'Student',  'subject': 'Enrolled in: [Course Name]'},
        {'icon': '🎓', 'event': 'New Student Enrolled',       'recipient': 'Teacher',  'subject': 'New Student Enrolled'},
        {'icon': '📖', 'event': 'New Lesson Published',       'recipient': 'All enrolled students', 'subject': 'New Lesson: [Title]'},
        {'icon': '📝', 'event': 'New Assignment Created',     'recipient': 'All enrolled students', 'subject': 'New Assignment: [Title]'},
        {'icon': '📬', 'event': 'Assignment Submitted',       'recipient': 'Teacher',  'subject': 'New Submission Received'},
        {'icon': '🏆', 'event': 'Grade Posted',               'recipient': 'Student',  'subject': 'Your Grade is Ready'},
        {'icon': '✅', 'event': 'Account Activated',          'recipient': 'User',     'subject': 'Account Activated'},
        {'icon': '⛔', 'event': 'Account Deactivated',        'recipient': 'User',     'subject': 'Account Deactivated'},
    ]

    context = {
        'triggers': triggers,
        'email_backend': django_settings.EMAIL_BACKEND,
        'default_from': django_settings.DEFAULT_FROM_EMAIL,
        'site_url': django_settings.SITE_URL,
        'total_students': User.objects.filter(role='student').count(),
        'total_teachers': User.objects.filter(role='teacher').count(),
        'users_with_email': User.objects.exclude(email='').count(),
    }
    return render(request, 'lms/admin/email_settings.html', context)


@admin_required
def admin_send_test_email(request):
    """Admin sends a test email to verify the email config is working."""
    from django.core.mail import send_mail
    from django.conf import settings as django_settings

    if request.method == 'POST':
        test_email = request.POST.get('test_email', '').strip()
        template_type = request.POST.get('template_type', 'welcome')

        if not test_email:
            messages.error(request, "Please enter a valid email address.")
            return redirect('admin_send_test_email')

        # Build a fake context for test emails
        test_context = {
            'user': request.user,
            'teacher': request.user,
            'student': request.user,
            'site_name': 'EduLMS',
            'login_url': f"{django_settings.SITE_URL}/login/",
            'raw_password': 'test_password_123',
        }

        # Pick which template to test
        templates = {
            'welcome':    ('Welcome to EduLMS! [TEST]',       'welcome.html'),
            'enrollment': ('Enrollment Confirmed [TEST]',      'enrollment_confirmation.html'),
            'assignment': ('New Assignment Posted [TEST]',     'new_assignment.html'),
            'grade':      ('Your Grade is Ready [TEST]',       'grade_posted.html'),
        }
        subject, template_name = templates.get(template_type, templates['welcome'])

        # Add dummy objects for templates that need them
        from .models import Course, Assignment, Submission
        dummy_course = Course(title='Sample Course', id=1)
        dummy_assignment = Assignment(
            title='Sample Assignment', max_marks=100, id=1,
            description='This is a test assignment.'
        )
        dummy_assignment.course = dummy_course
        test_context['course'] = dummy_course
        test_context['assignment'] = dummy_assignment
        test_context['course_url'] = f"{django_settings.SITE_URL}/student/course/1/"
        test_context['submit_url'] = f"{django_settings.SITE_URL}/student/submit/1/"
        test_context['grades_url'] = f"{django_settings.SITE_URL}/student/grades/"

        from .emails import send_email_notification
        success = send_email_notification(subject, template_name, test_context, [test_email])

        if success:
            messages.success(request, f"Test email sent to {test_email}! Check your inbox (or terminal if using console backend).")
        else:
            messages.error(request, "Failed to send test email. Check your email settings in settings.py and the server logs.")

        return redirect('admin_email_settings')

    return render(request, 'lms/admin/test_email.html')
