
# IT Asset Manager – Enterprise Edition

![Version](https://img.shields.io/badge/version-2.0.0-blue)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite)
![HTMX](https://img.shields.io/badge/HTMX-3366CC)
![UnoCSS](https://img.shields.io/badge/UnoCSS-333333)

## Overview

IT Asset Manager is a web-based application designed
to manage corporate IT assets, employees, asset
assignments, and asset lifecycle operations.

The Enterprise Edition extends the original MVP with
authentication, role-based authorization, assignment
history, advanced filtering, Excel integration, and
automated testing.

The project focuses on backend development,
object-oriented programming, database management,
and practical business logic.

## Features

### Dashboard

- Asset inventory overview
- Available, assigned, and retired asset statistics
- Asset utilization
- Purchase value and current asset value
- Dynamic asset depreciation calculation

### Asset Management

- Create, view, update, and delete assets
- Asset tags and serial numbers
- Manufacturer and model information
- Location and purchase information
- Asset detail pages
- Advanced search, filtering, and sorting
- Pagination

### Employee Management

- Create, view, update, and delete employees
- Employee detail pages
- Assigned asset overview
- Department filtering
- Dynamic asset count
- Search, sorting, and pagination

### Asset Lifecycle

Assets follow a controlled lifecycle:

```mermaid
stateDiagram-v2
    [*] --> Available
    Available --> Assigned: Assign
    Assigned --> Available: Release
    Available --> Retired: Retire
    Retired --> [*]
```

Business rules prevent invalid asset transitions.

Assignment history records employee names,
assignment dates, and release dates.

### Authentication and Authorization

The application uses Django's authentication and
permission system.

| Feature | Administrator | IT Manager | Viewer |
|---|---|---|---|
| View dashboard | Yes | Yes | Yes |
| View assets | Yes | Yes | Yes |
| View employees | Yes | Yes | Yes |
| Create records | Yes | Yes | No |
| Update records | Yes | Yes | No |
| Delete records | Yes | No | No |
| Assign assets | Yes | Yes | No |
| Release assets | Yes | Yes | No |
| Retire assets | Yes | Yes | No |
| Excel import | Yes | Yes | No |
| Excel export | Yes | Yes | Yes |

### Excel Integration

- Export asset inventory to Excel
- Import new assets from Excel files
- Input validation
- Duplicate prevention
- Transaction-based import
- File size and row limits

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web framework |
| SQLite | Relational database |
| Django ORM | Database operations |
| Django Templates | Server-side rendering |
| HTMX | Dynamic user interface |
| UnoCSS | Styling |
| openpyxl | Excel integration |
| python-dotenv | Environment configuration |
| Git | Version control |
| GitHub | Source code hosting |

## Application Architecture

```mermaid
flowchart TD
    A[Browser / HTMX] --> B[Django URL Routing]
    B --> C[Authentication and Authorization]
    C --> D[Views]
    D --> E[Forms and Validation]
    D --> F[Models and Business Logic]
    D --> G[Excel Integration]
    E --> F
    G --> F
    F --> H[Django ORM]
    H --> I[(SQLite Database)]
    F --> J[Valuation Strategies]
    D --> K[Django Templates]
    K --> A
```

## Object-Oriented Programming

The project demonstrates the following concepts:

- Classes and objects
- Inheritance
- Encapsulation
- Abstraction
- Polymorphism
- Abstract base classes
- Strategy Pattern
- Factory Pattern

Asset depreciation is implemented using valuation
strategies, allowing different asset categories
to follow different calculation rules.

## Backend Concepts

- Django ORM and QuerySets
- Database relationships
- Database migrations
- Model and form validation
- Custom management commands
- Authentication middleware
- Permission-based access control
- Django signals
- Database transactions
- Aggregation and annotations
- Pagination
- Automated testing

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/LudkaMotylikova/it-asset-manager-enterprise.git
cd it-asset-manager-enterprise
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file using `.env.example`.

Generate a Django secret key:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Add the generated key to `.env`:

```env
SECRET_KEY=your-generated-secret-key
```

### 6. Apply database migrations

```bash
python manage.py migrate
```

### 7. Configure application roles

```bash
python manage.py setup_roles
```


### 8. Create a superuser

```bash
python manage.py createsuperuser
```

Follow the prompts to create your own username,
email address, and password.

Use these credentials to sign in to the application.
The superuser account has full access to all
application features.

Additional users can be created through the Django
Admin interface and assigned to one of the following roles:

- Administrator
- IT Manager
- Viewer

No predefined user accounts or personal credentials
are included in this repository.


### 9. Start the development server

```bash
python manage.py runserver
```

Open the application:

http://127.0.0.1:8000/

Django administration:

http://127.0.0.1:8000/admin/

## Automated Testing

Run the automated test suite:

```bash
python manage.py test
```

The test suite covers application functionality,
business rules, authentication, and authorization.

## Security

- Django authentication
- Role-based permissions
- CSRF protection
- Server-side validation
- Environment-based secret key configuration
- Protected application views

Production deployment requires additional
environment-specific security configuration.


## Live Demo

The Enterprise Edition is available online.

[Launch IT Asset Manager – Live Demo](https://lvdeveloper.eu.pythonanywhere.com/)

### Demo Accounts

Explore the application using one of the following accounts:

| Role | Username | Password |
|---|---|---|
| Administrator | demo_admin | ExploreAssets2026! |
| Viewer | demo_viewer | BrowseAssets2026! |

### Administrator

- Create, update, and delete assets and employees
- Assign, release, and retire assets
- View assignment history
- Import and export Excel files
- Explore all application features

### Viewer

- View dashboard statistics
- Browse assets and employees
- View asset details and assignment history
- Search, filter, and sort records
- Export assets to Excel

### Demo Environment

- Hosted on PythonAnywhere
- Secured with HTTPS
- Separate SQLite database
- Fictional demonstration data
- Role-based access control

This is a shared demonstration environment.
Changes made by visitors may be visible to other users.

Demo data may be periodically restored.
Please do not enter personal or confidential information.


## Project Versions

### Version 1.0 – MVP

Initial asset and employee management application.

[View the original MVP repository](https://github.com/LudkaMotylikova/it-asset-manager)

### Version 2.0 – Enterprise Edition

Extended application with authentication,
authorization, asset lifecycle management,
assignment history, Excel integration, advanced
employee management, and automated testing.

## Project Purpose

This project was developed as a learning and
portfolio project focused on Python, Django,
object-oriented programming, backend architecture,
and enterprise business logic.

## Author

LV Developer
