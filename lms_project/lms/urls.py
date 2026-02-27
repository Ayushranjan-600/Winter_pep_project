"""
urls.py - URL patterns for the LMS application.

Organized by role:
- Auth: /register, /login, /logout
- General: /dashboard, /profile
- Student: /courses, /my-courses, /enroll, /lesson, /submit, /grades
- Teacher: /teacher/...
- Admin: /admin-panel/...
"""

from django.urls import path
from . import views

urlpatterns = [

    # ─── Authentication ───────────────────────────
    path('', views.login_view, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # ─── General ──────────────────────────────────
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('profile/', views.edit_profile, name='edit_profile'),

    # ─── Student ──────────────────────────────────
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/courses/', views.course_list, name='course_list'),
    path('student/my-courses/', views.my_courses, name='my_courses'),
    path('student/enroll/<int:course_id>/', views.enroll_course, name='enroll_course'),
    path('student/course/<int:course_id>/', views.course_detail_student, name='course_detail_student'),
    path('student/lesson/<int:lesson_id>/', views.lesson_detail, name='lesson_detail'),
    path('student/submit/<int:assignment_id>/', views.submit_assignment, name='submit_assignment'),
    path('student/grades/', views.my_grades, name='my_grades'),

    # ─── Teacher ──────────────────────────────────
    path('teacher/dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/course/create/', views.create_course, name='create_course'),
    path('teacher/course/<int:course_id>/', views.teacher_course_detail, name='teacher_course_detail'),
    path('teacher/course/<int:course_id>/edit/', views.edit_course, name='edit_course'),
    path('teacher/course/<int:course_id>/delete/', views.delete_course, name='delete_course'),
    path('teacher/course/<int:course_id>/lesson/add/', views.add_lesson, name='add_lesson'),
    path('teacher/lesson/<int:lesson_id>/edit/', views.edit_lesson, name='edit_lesson'),
    path('teacher/lesson/<int:lesson_id>/delete/', views.delete_lesson, name='delete_lesson'),
    path('teacher/course/<int:course_id>/assignment/add/', views.add_assignment, name='add_assignment'),
    path('teacher/assignment/<int:assignment_id>/edit/', views.edit_assignment, name='edit_assignment'),
    path('teacher/assignment/<int:assignment_id>/delete/', views.delete_assignment, name='delete_assignment'),
    path('teacher/assignment/<int:assignment_id>/submissions/', views.view_submissions, name='view_submissions'),
    path('teacher/submission/<int:submission_id>/grade/', views.grade_submission, name='grade_submission'),

    # ─── Admin Panel ──────────────────────────────
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/users/', views.admin_users, name='admin_users'),
    path('admin-panel/users/add-teacher/', views.admin_add_teacher, name='admin_add_teacher'),
    path('admin-panel/users/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),
    path('admin-panel/users/<int:user_id>/toggle/', views.admin_toggle_user, name='admin_toggle_user'),
    path('admin-panel/courses/', views.admin_courses, name='admin_courses'),
    path('admin-panel/courses/<int:course_id>/delete/', views.admin_delete_course, name='admin_delete_course'),


    # ─── Admin Email Notifications ────────────────
path('admin-panel/emails/', views.admin_email_settings, name='admin_email_settings'),
path('admin-panel/emails/test/', views.admin_send_test_email, name='admin_send_test_email'),
]