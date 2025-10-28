# Quote Management System (Student Portfolio)

A Django-based web app to create, manage, and process sales quotes with role-based access (Sales, HQ, Admin), customer management, discounts, and reporting. Built as a team project and refined for portfolio presentation.

## Why I Built This
- Practice full-stack development with Django and MySQL
- Implement real business workflows (quotes → authorization → order)
- Learn secure authentication, session management, and clean architecture

## Features
- Quote lifecycle: Draft → Finalized → Authorized → Ordered
- Roles: Sales, HQ, Admin (permission-based flows)
- Items, discounts (percent/fixed), commission calculation
- Notes on quotes, contact capture, reports by month/employee
- External API integration (NIU PurchaseOrder endpoint)

## Tech Stack
- Django 5, Python 3
- MySQL (via PyMySQL)
- HTML/CSS + Bootstrap (templates)

## Run Locally (Windows)
```powershell
# From project root
python -m venv venv
venv\Scripts\Activate
pip install -r requirements.txt

# Create DB (if not already existing)
# Ensure MySQL has a database named: my_quote_system
# Optionally load schema/sample data
# mysql -u root -p my_quote_system < database\scheme_script.txt
# mysql -u root -p my_quote_system < database\data_script.txt

# Configure DB in quote/settings.py
# NAME=my_quote_system, USER=root, PASSWORD=yourpassword, HOST=127.0.0.1, PORT=3307 (or your port)

python manage.py migrate
python manage.py runserver
```
Open `http://127.0.0.1:8000/`

## Project Structure
```
quoteSystem-main/
├── Final_locals/         # Main app (registered as Final_locals)
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── forms.py
│   └── Templates/locals/*.html
├── quote/                # Project settings & URLs
│   ├── settings.py
│   └── urls.py
├── database/             # Schema and sample data
└── README.md
```

## What I Learned
- Designing a relational schema that supports quotes, items, notes, statuses, discounts, and commission
- Implementing role-based flows in Django (Sales/HQ/Admin)
- Building maintainable views with clear responsibilities and docstrings
- Using sessions securely for user state (welcome, quote selection)
- Integrating with an external HTTP API (request/response handling, errors)
- Writing custom template tags/filters and organizing templates
- Defining clean forms with validation and generated IDs
- Production-minded settings (ALLOWED_HOSTS, SECRET_KEY, env vars)

## Skills Demonstrated
- Backend: Django ORM, query optimization, view logic, form handling
- Database: MySQL schema design, foreign keys, data integrity
- Security: Password hashing, CSRF, session management, environment config
- Frontend: Template inheritance, Bootstrap UI, form UX
- Engineering: Code documentation, error handling, modular structure, git workflows

## Future Enhancements
- PDF quote export and email notifications
- Better search/filters, pagination
- Public customer portal
- Containerized deployment (Docker + Compose)

## Screenshots (Add your own)
- Login, Dashboard, Create Quote, Modify Quote, Reports

## License
MIT
