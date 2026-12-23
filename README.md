# CrimsonCore — Blood Bank Management System

IT301 – Advanced Programming Tools | Semester Project  
Instructor: Dr. Ahmed Ali Mohammed Warad

## Project Description

CrimsonCore is a Python and SQLite blood bank management application with a Streamlit web interface. It helps blood bank staff register donors, track blood unit inventory, validate donor eligibility and blood group compatibility, fulfill hospital requests, and export stock reports.

## Project Structure

- `gui/main.py` — Streamlit GUI (`Overview`, `Donors`, `Blood Stock`, `Requests`)
- `code/config.py` — Constants, blood group compatibility map, and file paths
- `code/models.py` — Dataclass models (`Donor`, `BloodUnit`, `BloodRequest`)
- `code/validators.py` — Input validation for donors, units, and requests
- `code/services.py` — CRUD, search, and compatibility-based blood issuing
- `code/reports.py` — Stock summary, CSV export, and activity log helpers
- `database/database.py` — SQLite connection manager, table setup, and CSV seeding
- `database/schema.sql` — SQLite database schema (`donors`, `blood_units`, `requests`)
- `database/sample_donors.csv` — Sample donor records loaded on first run
- `docs/` — Group info, technical report, and presentation outline

## Installation Requirements

- Python 3.10 or newer
- pip

## Required Python Libraries

- `streamlit` (GUI framework)
- Standard library modules: `sqlite3`, `csv`, `datetime`, `os`, `contextlib`

Install dependencies:

```bash
pip install -r requirements.txt
```

## Database Setup

No manual database setup is required. On first run, `Database` in `database.py` executes `schema.sql` to create `crimsoncore.db` and loads sample records from `sample_donors.csv` if the database is empty.

## How to Run the Application

```bash
streamlit run gui/main.py
```

If `python` points to an older version on Windows, use:

```bash
py -3 -m streamlit run gui/main.py
```

## Main Features

- **Overview Dashboard**: Live available unit counts, total volume (ml), low-stock alerts (`< 2` units), blood group bar chart, recent activity log, and CSV report export.
- **Donor Directory**: Register, search (by name, phone, or blood group), update, and delete donors with age (`18–65`) and duplicate-phone validation.
- **Blood Stock Inventory**: Log collected blood units linked to donors, filter by blood group and status (`Available`, `Issued`, `Expired`), update unit status, and delete records.
- **Hospital Requests & Compatibility Issue**: Create blood requests and issue compatible available units automatically using ABO/Rh compatibility rules.

## Team Members

- Omar Youssef — `2124007`
