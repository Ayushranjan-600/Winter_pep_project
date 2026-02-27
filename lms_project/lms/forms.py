"""
forms.py - Django forms for the LMS application.
Forms handle user input and validation.
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Profile, Course, Lesson, Assignment, Submission


# ─────────────────────────────────────────────
# STUDENT REGISTRATION FORM
# ─────────────────────────────────────────────
class StudentRegistrationForm(UserCreationForm):
    """
    Registration form for new students.
    Extends Django's built-in UserCreationForm (handles password hashing).
    """
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=50, required=True)
    last_name = forms.CharField(max_length=50, required=True)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']

    def save(self, commit=True):
        """Override save to set role as 'student' automatically."""
        user = super().save(commit=False)
        user.role = 'student'
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user


# ─────────────────────────────────────────────
# PROFILE EDIT FORM
# ─────────────────────────────────────────────
class ProfileForm(forms.ModelForm):
    """Form to update user profile (bio + image)."""
    first_name = forms.CharField(max_length=50, required=False)
    last_name = forms.CharField(max_length=50, required=False)
    email = forms.EmailField(required=False)

    class Meta:
        model = Profile
        fields = ['bio', 'profile_image']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
        }


# ─────────────────────────────────────────────
# COURSE FORM (for teachers)
# ─────────────────────────────────────────────
class CourseForm(forms.ModelForm):
    """Form to create or edit a course."""
    class Meta:
        model = Course
        fields = ['title', 'description', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
        }


# ─────────────────────────────────────────────
# LESSON FORM (for teachers)
# ─────────────────────────────────────────────
class LessonForm(forms.ModelForm):
    """Form to create or edit a lesson inside a course."""
    class Meta:
        model = Lesson
        fields = ['title', 'content', 'pdf_file', 'order']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 8}),
        }


# ─────────────────────────────────────────────
# ASSIGNMENT FORM (for teachers)
# ─────────────────────────────────────────────
class AssignmentForm(forms.ModelForm):
    """Form to create or edit an assignment."""
    class Meta:
        model = Assignment
        fields = ['title', 'description', 'due_date', 'max_marks']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
            'due_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


# ─────────────────────────────────────────────
# SUBMISSION FORM (for students)
# ─────────────────────────────────────────────
class SubmissionForm(forms.ModelForm):
    """Form for students to upload their assignment submission."""
    class Meta:
        model = Submission
        fields = ['file']


# ─────────────────────────────────────────────
# GRADING FORM (for teachers)
# ─────────────────────────────────────────────
class GradeForm(forms.ModelForm):
    """Form for teachers to assign marks and feedback to a submission."""
    class Meta:
        model = Submission
        fields = ['marks', 'feedback']
        widgets = {
            'feedback': forms.Textarea(attrs={'rows': 4}),
        }


# ─────────────────────────────────────────────
# ADD TEACHER FORM (for admin)
# ─────────────────────────────────────────────
class AddTeacherForm(UserCreationForm):
    """Form for admin to create a new teacher account."""
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=50, required=True)
    last_name = forms.CharField(max_length=50, required=True)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'teacher'
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user
