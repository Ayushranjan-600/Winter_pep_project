#!/bin/bash
# ─────────────────────────────────────────────────────────
# LMS Project Setup Script
# Run this once to set up the database and create admin user
# ─────────────────────────────────────────────────────────

echo "📦 Installing dependencies..."
pip install -r requirements.txt

echo "🗄  Running migrations..."
python manage.py makemigrations
python manage.py migrate

echo "🔑 Creating admin user..."
echo "from lms.models import User; from lms.models import Profile; u=User.objects.create_superuser('admin', 'admin@lms.com', 'admin123'); u.role='admin'; u.first_name='Admin'; u.save(); Profile.objects.create(user=u); print('Admin created: username=admin, password=admin123')" | python manage.py shell

echo "🏫 Creating sample teacher..."
echo "from lms.models import User, Profile; t=User.objects.create_user('teacher1', 'teacher@lms.com', 'teacher123'); t.role='teacher'; t.first_name='Jane'; t.last_name='Smith'; t.save(); Profile.objects.create(user=t); print('Teacher created: username=teacher1, password=teacher123')" | python manage.py shell

echo ""
echo "✅ Setup complete!"
echo ""
echo "🚀 Start the server: python manage.py runserver"
echo ""
echo "🔐 Login credentials:"
echo "   Admin:   username=admin    password=admin123"
echo "   Teacher: username=teacher1 password=teacher123"
echo "   (Students can self-register at /register/)"
echo ""
echo "🌐 Visit: http://127.0.0.1:8000"
