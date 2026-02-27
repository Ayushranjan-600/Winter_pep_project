# 🎓 EduLMS — Django Learning Management System

A full-featured Learning Management System built with Django 4.2, Bootstrap 5, and SQLite3.

---

## 📁 Project Structure

```
lms_project/
├── manage.py
├── requirements.txt
├── setup.sh
├── lms_project/
│   ├── settings.py        ← Django configuration
│   ├── urls.py            ← Main URL routing
│   └── wsgi.py
└── lms/
    ├── models.py          ← All database models
    ├── views.py           ← All business logic & views
    ├── urls.py            ← App URL patterns
    ├── forms.py           ← All Django forms
    ├── admin.py           ← Django admin registration
    └── templates/lms/
        ├── base.html           ← Sidebar layout
        ├── login.html
        ├── register.html
        ├── profile.html
        ├── student/
        │   ├── dashboard.html
        │   ├── course_list.html
        │   ├── my_courses.html
        │   ├── course_detail.html
        │   ├── lesson_detail.html
        │   ├── submit_assignment.html
        │   └── grades.html
        ├── teacher/
        │   ├── dashboard.html
        │   ├── course_form.html
        │   ├── course_detail.html
        │   ├── lesson_form.html
        │   ├── assignment_form.html
        │   ├── submissions.html
        │   ├── grade_form.html
        │   └── confirm_delete.html
        └── admin/
            ├── dashboard.html
            ├── users.html
            ├── add_teacher.html
            ├── courses.html
            ├── confirm_delete_user.html
            └── confirm_delete_course.html
```

---

## 🗄️ Database Models

| Model       | Key Fields                                              |
|-------------|--------------------------------------------------------|
| User        | username, email, role (student/teacher/admin)          |
| Profile     | user (1-to-1), bio, profile_image                      |
| Course      | title, description, teacher (FK→User)                  |
| Enrollment  | student (FK→User), course (FK→Course)                  |
| Lesson      | title, content, pdf_file, order, course (FK→Course)    |
| Assignment  | title, description, due_date, max_marks, course (FK)   |
| Submission  | assignment (FK), student (FK), file, marks, feedback   |

---

## 🚀 Step-by-Step Run Instructions

### 1. Prerequisites
- Python 3.9+ installed
- pip available

### 2. Navigate to project directory
```bash
cd lms_project
```

### 3. (Recommended) Create a virtual environment
```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Run migrations (creates the SQLite3 database)
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create an Admin user
```bash
python manage.py shell
```
Then in the shell:
```python
from lms.models import User, Profile

# Create admin
admin = User.objects.create_superuser('admin', 'admin@lms.com', 'admin123')
admin.role = 'admin'
admin.first_name = 'Admin'
admin.save()
Profile.objects.create(user=admin)

# Create a sample teacher
teacher = User.objects.create_user('teacher1', 'teacher@lms.com', 'teacher123')
teacher.role = 'teacher'
teacher.first_name = 'Jane'
teacher.last_name = 'Smith'
teacher.save()
Profile.objects.create(user=teacher)

exit()
```

### 7. (Optional) Use the automated setup script
```bash
bash setup.sh
```

### 8. Start the development server
```bash
python manage.py runserver
```

### 9. Open in browser
```
http://127.0.0.1:8000
```

---

## 🔐 Default Login Credentials

| Role    | Username   | Password    |
|---------|-----------|-------------|
| Admin   | admin     | admin123    |
| Teacher | teacher1  | teacher123  |
| Student | *(self-register at /register/)* |

---

## 🌐 Key URLs

| URL                   | Description                     |
|-----------------------|---------------------------------|
| `/`                   | Login page                      |
| `/register/`          | Student registration            |
| `/dashboard/`         | Role-based redirect             |
| `/student/dashboard/` | Student home                    |
| `/student/courses/`   | Browse all courses              |
| `/student/my-courses/`| Enrolled courses                |
| `/student/grades/`    | View grades                     |
| `/teacher/dashboard/` | Teacher home                    |
| `/teacher/course/create/` | Create a new course         |
| `/admin-panel/`       | Admin dashboard                 |
| `/admin-panel/users/` | Manage all users                |
| `/admin/`             | Django built-in admin panel     |

---

## 🎭 Role Features Summary

### 👨‍🎓 Student
- Self-register and login
- Browse all active courses
- Enroll in courses
- View lessons (text + download PDF)
- Submit assignments (file upload)
- View graded results

### 👩‍🏫 Teacher
- Login (created by admin)
- Create / edit / delete courses
- Add lessons with text content and PDF uploads
- Create assignments with due dates
- View student submissions
- Grade submissions with marks and feedback

### 🔑 Admin
- Full user management (activate/deactivate/delete)
- Add teacher accounts
- View and delete all courses
- System statistics overview
- Access Django admin panel at `/admin/`

---

## 🔧 Configuration Notes

- **Database:** SQLite3 (file: `db.sqlite3`, auto-created)
- **Media files:** Stored in `media/` folder (PDF uploads, profile images)
- **Static files:** Bootstrap 5 loaded via CDN (no npm needed)
- **Authentication:** Django's built-in system with password hashing
- **Role control:** Custom `User.role` field + view decorators

---

## 📦 requirements.txt

```
Django==4.2.7
Pillow==10.1.0
```
