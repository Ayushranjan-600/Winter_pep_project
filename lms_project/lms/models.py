"""
models.py - Database models for the LMS application.

Contains:
- User: Extended Django user with role field (student/teacher/admin)
- Profile: Additional user info (bio, profile image)
- Course: A course created by a teacher
- Enrollment: Links students to courses
- Lesson: Content within a course (text + optional PDF)
- Assignment: Task assigned within a course
- Submission: Student's file submission for an assignment
"""

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


# ─────────────────────────────────────────────
# USER MODEL — extends Django's built-in User
# ─────────────────────────────────────────────
class User(AbstractUser):
    """
    Custom user model that adds a 'role' field.
    Roles: student, teacher, admin
    """
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('teacher', 'Teacher'),
        ('admin', 'Admin'),
    )
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default='student',
        help_text="User role determines what they can see and do."
    )

    def is_student(self):
        return self.role == 'student'

    def is_teacher(self):
        return self.role == 'teacher'

    def is_admin(self):
        return self.role == 'admin'

    def __str__(self):
        return f"{self.username} ({self.role})"


# ─────────────────────────────────────────────
# PROFILE MODEL — extra info for each user
# ─────────────────────────────────────────────
class Profile(models.Model):
    """
    One-to-one extension of the User model.
    Stores bio and profile image.
    Auto-created when a user registers.
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,  # Delete profile if user is deleted
        related_name='profile'
    )
    bio = models.TextField(blank=True, null=True, help_text="Short biography")
    profile_image = models.ImageField(
        upload_to='profiles/',  # Saved to media/profiles/
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile of {self.user.username}"


# ─────────────────────────────────────────────
# COURSE MODEL — a course created by a teacher
# ─────────────────────────────────────────────
class Course(models.Model):
    """
    Represents a course in the LMS.
    Each course belongs to one teacher.
    """
    title = models.CharField(max_length=200)
    description = models.TextField(help_text="What this course is about")
    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='courses_taught',
        limit_choices_to={'role': 'teacher'}  # Only teachers can own courses
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    def student_count(self):
        """Returns number of enrolled students."""
        return self.enrollments.count()


# ─────────────────────────────────────────────
# ENROLLMENT MODEL — student joined a course
# ─────────────────────────────────────────────
class Enrollment(models.Model):
    """
    Links a student to a course (many-to-many via explicit model).
    Tracks when the student enrolled.
    """
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='enrollments',
        limit_choices_to={'role': 'student'}
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'course')  # Prevent duplicate enrollments

    def __str__(self):
        return f"{self.student.username} → {self.course.title}"


# ─────────────────────────────────────────────
# LESSON MODEL — content within a course
# ─────────────────────────────────────────────
class Lesson(models.Model):
    """
    A lesson belongs to a course.
    Can contain text content and/or a downloadable PDF file.
    """
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='lessons'
    )
    title = models.CharField(max_length=200)
    content = models.TextField(help_text="Text content of the lesson")
    pdf_file = models.FileField(
        upload_to='lessons/pdfs/',  # Saved to media/lessons/pdfs/
        blank=True,
        null=True,
        help_text="Optional PDF material"
    )
    order = models.PositiveIntegerField(default=0, help_text="Display order in course")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']  # Show lessons in order

    def __str__(self):
        return f"{self.course.title} – {self.title}"


# ─────────────────────────────────────────────
# ASSIGNMENT MODEL — a task for students
# ─────────────────────────────────────────────
class Assignment(models.Model):
    """
    An assignment is created by a teacher for a course.
    Students submit files as their answers.
    """
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='assignments'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(help_text="What students need to do")
    due_date = models.DateTimeField(help_text="Deadline for submission")
    created_at = models.DateTimeField(auto_now_add=True)
    max_marks = models.PositiveIntegerField(default=100)

    def __str__(self):
        return f"{self.course.title} – {self.title}"

    def is_past_due(self):
        """Check if the assignment deadline has passed."""
        return timezone.now() > self.due_date


# ─────────────────────────────────────────────
# SUBMISSION MODEL — student uploads for assignment
# ─────────────────────────────────────────────
class Submission(models.Model):
    """
    A student's submission for an assignment.
    Teacher can then grade it by adding marks and feedback.
    """
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='submissions',
        limit_choices_to={'role': 'student'}
    )
    file = models.FileField(
        upload_to='submissions/',  # Saved to media/submissions/
        help_text="Student's submitted file"
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    marks = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Marks awarded by teacher (out of assignment max_marks)"
    )
    feedback = models.TextField(blank=True, null=True, help_text="Teacher's feedback")
    is_graded = models.BooleanField(default=False)

    class Meta:
        unique_together = ('assignment', 'student')  # One submission per student per assignment

    def __str__(self):
        return f"{self.student.username} → {self.assignment.title}"
