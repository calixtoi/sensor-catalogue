# Palfinger Sensor Component Catalogue

Internal Django web application for browsing and searching Palfinger crane sensor components by part number.

## Quick Start

```bash
# 1. Create and activate virtual environment
py -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
py manage.py migrate

# 4. Load initial catalogue data
py manage.py load_catalogue_data

# 5. Create admin user
py manage.py createsuperuser

# 6. Run development server
py manage.py runserver
```

Open http://127.0.0.1:8000

## URL Structure

| URL | Description |
|-----|-------------|
| `/` | Home – category overview + search |
| `/search/?q=EEA12875` | Search results |
| `/category/optical/` | Browse a category |
| `/component/EEA12875/` | Component detail page |
| `/api/v1/` | REST API (DRF browsable) |
| `/admin/` | Django Admin |

## Admin Credentials (development)

- Username: `admin`
- Password: `admin123`  ← change before production

## Adding Components

**Via Admin UI:** `/admin/catalogue/component/add/`

**Via CSV import:** In the admin component list, use the *Import* button. Required columns: `part_number`, `name`, `category`, `voltage`, `connector_type`.

**Via management command:** Edit `catalogue/management/commands/load_catalogue_data.py` and re-run.

## Category Hierarchy

```
Sensors
├── Position and Distance Measurement
├── Object Detection
├── Angle Measurement
└── Pressure Measurement

Signal Devices
├── Acoustical
└── Optical

General Information
├── Terms and Abbreviations
├── Strategic Focus
└── Contact Information
```

## REST API

Browse the API at `/api/v1/`:

```
GET /api/v1/components/                  # List all components
GET /api/v1/components/EEA12875/         # Component detail
GET /api/v1/components/?search=tower     # Search
GET /api/v1/categories/                  # All categories
GET /api/v1/categories/optical/components/  # Components in category
```

## Tech Stack

- Django 5 + Django REST Framework
- Bootstrap 5 + Bootstrap Icons
- SQLite (dev) — swap to PostgreSQL for production
- django-import-export for CSV admin imports
- Pillow for image uploads
