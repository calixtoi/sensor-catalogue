# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Internal Django 5 web application for browsing and searching Palfinger crane sensor components by part number. The Django project is named `palfinger_catalogue`; the main app is `catalogue`; a separate `api` app exposes a DRF REST API.

## Common Commands

```powershell
# PowerShell execution policy blocks .ps1 — use the venv python directly
venv\Scripts\python.exe manage.py runserver
venv\Scripts\python.exe manage.py migrate
venv\Scripts\python.exe manage.py makemigrations
venv\Scripts\python.exe manage.py load_catalogue_data
venv\Scripts\python.exe manage.py shell
venv\Scripts\python.exe manage.py createsuperuser
```

There are no automated tests yet.

## Architecture

### Django apps

| App | Purpose |
|-----|---------|
| `catalogue` | Models, views, forms, templates, admin, template tags, PDF parser |
| `api` | DRF serializers + ViewSets; mounted at `/api/v1/` |
| `palfinger_catalogue` | Project settings and root URL conf |

### Data model

```
Category (self-referential FK, up to 4 levels deep)
└── Component (FK → Category)
    ├── Specification (key/value pairs, ordered)
    └── Datasheet (versioned PDF files)
        └── DatasheetSection (parsed PDF rows, typed by section)
User (Django built-in)
└── UserProfile (OneToOne → User)   ← approval gate for editors
```

- `Category.parent` is nullable; root categories have `parent=None`.
- `Component` has many flat fields (electrical, mechanical, connectivity, sensor interface) in addition to the `Specification` inline. Prefer `Specification` for arbitrary key/value data; use the flat fields for well-known attributes indexed for search.
- Only one `Datasheet` per component should have `is_current=True`. `DatasheetAdmin.save_model` enforces this automatically and auto-assigns version numbers.
- `DatasheetSection.section` is one of: `pin_assignment`, `electrical`, `performance`, `dimensions`, `environmental`, `general`, `other`.
- `UserProfile.is_approved` gates editing access. Staff users bypass the check. Admin approves users via `/admin/catalogue/userprofile/` (list has inline checkbox).

### Category tree (current structure)

Object Detection is 4 levels max; Angle Measurement goes 5 levels deep (intentional, user-requested).

```
Sensors
  Position and Distance Measurement
    Linear Encoder - Rope
      SL00/GS80, SL00/GS130, SL00/GS160, SL00/GS210, SL30/GS86, SL30/GS130
    Linear Encoder - Cylinder
      HLT1100 – Ø56×L40mm, HLT1100 – Ø56×L63mm, HLT1100 – Ø48×L21mm
    Tank Sensor
      ITS-65
  Object Detection
    Cylindrical Design
      IFC, IG and IGC, XS1N
    Rectangular Design
      XS7, IL
    Pressure-Resistant Design
      KJD, BHS
    UB1000
  Angle Measurement
    Rotary Encoder
      Single Turn
        TBN25  ← EEA11087, EEA14709, YE81753, EEA9819A  (manufacturer: TWK)
        TBN58  ← EEA12097B, EEA11086A, EEA11086, EEA14710, EEA18563  (manufacturer: TWK)
      Multi Turn
        MH-II-GS60  ← YE81715, EEA16790  (manufacturer: FSG)
    Inclination Encoder  ← empty, awaiting data
    Tilt Switch          ← empty, awaiting data
  Pressure Measurement
    EEA15200 (placeholder)
Signal Devices
  Acoustical
  Optical
General Information
  Terms and Abbreviations, Strategic Focus, Contact Information
```

Components loaded per category (61 total):
- Rope encoders (EEA12091, EEA10033, EEA10029, EEA12092, EEA10034, EEA10030, EEA11807/8, EEA14967/8, EEA17356, EEA15324, EEA18536, EEA15326/7/8) — 18 parts
- Cylinder encoders (EEA12093, EEA10035, EEA11803, EEA14711, YE81750) — 5 parts
- Tank sensors ITS-65 (EEA6328A–EEA6331A, EEA12592, EEA10031A) — 6 parts
- Inductive cylindrical (EEA3104, EEA4020, EEA2411, EEA3320, EEA2813, EEA12214) — 6 parts
- Inductive rectangular (EEA10020, EEA10193, EEA11573, EEA11513, EEA6379) — 5 parts
- Inductive pressure-resistant (EEA20037, EEA20038, EEA6089, EEA11606) — 4 parts
- Ultrasonic UB1000 (EEA6396, EEA13001) — 2 parts
- Single Turn TBN25 (EEA11087, EEA14709, YE81753, EEA9819A) — 4 parts
- Single Turn TBN58 (EEA12097B, EEA11086A, EEA11086, EEA14710, EEA18563) — 5 parts
- Multi Turn MH-II-GS60 (YE81715, EEA16790) — 2 parts
- Pressure transmitter (EEA15200) — 1 part
- Signal devices (EEA12875, EEA12876, EEA12877) — 3 parts

### User auth & editing

- `catalogue/forms.py` — `RegistrationForm`, `ComponentEditForm`, `SpecificationFormSet`
- `approved_required` decorator in `views.py` — redirects unauthenticated users to `/login/`, shows warning for pending users
- Approved users (and staff) see an **Edit Component** button on every component detail page
- The edit page (`component_edit.html`) covers all flat fields in grouped sections plus a formset for Specifications (add/edit/delete rows)
- Registration creates a `UserProfile` with `is_approved=False`; admin flips the flag

URLs added: `/register/`, `/login/`, `/logout/`, `/component/<part_number>/edit/`, `/component/<part_number>/upload-image/` (POST, `@approved_required`)

### PDF parsing pipeline

`catalogue/pdf_parser.py` → `parse_pdf_datasheet(file_path)` returns `[{section, key, value, order}]`.

Flow: pdfplumber extracts tables first (pin tables detected by leading digit rows), then falls back to regex against raw full text. Supports German + English datasheets. Requires `pdfplumber` (not in `requirements.txt` — install manually: `pip install pdfplumber`).

Auto-parse is triggered in `DatasheetAdmin.save_model` whenever a new file is uploaded. The admin action `Re-parse PDF` re-runs it on demand.

### Template tags (`catalogue/templatetags/catalogue_tags.py`)

- `{% sidebar_categories %}` — inclusion tag that renders the category sidebar. Prefetches all 4 levels; computes `active_slugs` from the current URL slug or the `component` in template context so the active trail is highlighted. L4 categories only expand when their L3 parent is in the active trail.
- `{{ key|section_label }}`, `{{ key|section_icon }}`, `{{ key|section_color }}` — map `DatasheetSection.section` keys to display strings and Bootstrap colour names.
- `{{ name|manufacturer_logo_url }}` — returns the static URL for `static/img/manufacturers/<name>.(png|jpg|jpeg|svg)` if it exists.

### Search

`catalogue/views.py:search` performs a single `Q`-object OR query across part number, name, description, category names (up to grandparent), specifications, and key sensor fields. No full-text search engine is used.

### REST API

DRF `DefaultRouter` registers two ViewSets in `api/views.py`:
- `CategoryViewSet` at `/api/v1/categories/`
- `ComponentViewSet` at `/api/v1/components/` — supports `?search=` query param

Pagination: 20 items per page.

### Media & static files

- Component images → `media/components/`
- Datasheet PDFs → `media/datasheets/<part_number>/<filename>`
- Static files source: `static/`; collected to `staticfiles/` via `collectstatic`

### Admin

`ComponentAdmin` uses `django-import-export` (`ImportExportModelAdmin`) — CSV import is available in the admin list view. The import ID field is `part_number`; category is resolved by name via `ForeignKeyWidget`.

`UserProfileAdmin` lists all registered users with an inline `is_approved` checkbox for quick approval.

### Seed data

`catalogue/management/commands/load_catalogue_data.py` is the single source of truth for all component data. It uses `update_or_create` on `part_number`, so re-running is safe. The command:
1. Calls `_build_categories()` to create/update the full category tree (44 categories)
2. Loads rope encoders, cylinder encoders, tank sensors, cylindrical/rectangular/pressure-resistant inductive sensors, ultrasonic sensors, single-turn rotary encoders (TBN25/TBN58), multi-turn rotary encoders (MH-II-GS60), pressure transmitter, signal devices
3. Clears and recreates `Specification` rows for every component on each run
4. Deletes obsolete part numbers before loading (hard-coded list)
5. Deletes orphaned intermediate categories (`inductive-sensors`, `ultrasonic-sensors`) if they exist from a prior run

Angle encoder fields used: `interface`, `resolution`, `cable_length`, `connector_type`, `node_address`; `v_signal=True` adds a spec row `('Output', 'CO-Safety + velocity signal', '')`; multi-turn adds spec row `('Gear Ratio', ratio, '')`.

Helper parsers: `_parse_connection(string)` splits `'0.2m, M12 Plug'` → `(cable_length, connector_type)`; `_parse_additional(string, interface)` splits `'0x21, 3500mm'` → `(node_address, max_range)`.

All `description` fields on components are intentionally empty — descriptive info lives in `Specification` rows so it appears in the structured table on the detail page.
