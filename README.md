# CrimsonCore — Blood Bank Management System

IT301 – Advanced Programming Tools | Semester Project  
Instructor: Dr. Ahmed Ali Mohammed Warad

## Project Description

CrimsonCore is a Python and SQLite blood bank management application with a Streamlit web interface. It helps blood bank staff register donors, track blood unit inventory, validate donor eligibility and blood group compatibility, fulfill hospital requests, and export stock reports.

## Installation Requirements

- Python 3.10 or newer
- pip

## Required Python Libraries

- `streamlit` (GUI framework)
- Standard library modules: `sqlite3`, `csv`, `datetime`, `os`

Install dependencies:

```bash
pip install -r requirements.txt
```

## Database Setup

No manual database setup is required. On first run, `BloodBankDB` in `db.py` automatically creates `crimsoncore.db` with three relational tables (`donors`, `blood_units`, and `requests`) and loads sample records if the database is empty.

## How to Run the Application

```bash
streamlit run app.py
```

If `python` points to an older version on Windows, use:

```bash
py -3 -m streamlit run app.py
```

## Main Features

- **Overview Dashboard**: Live available unit counts, total volume (ml), low-stock alerts (`< 2` units), blood group bar chart, recent activity log, and CSV report export.
- **Donor Directory**: Register, search (by name, phone, or blood group), update, and delete donors with age (`18–65`) and duplicate-phone validation.
- **Blood Stock Inventory**: Log collected blood units linked to donors, filter by blood group and status (`Available`, `Issued`, `Expired`), update unit status, and delete records.
- **Hospital Requests & Compatibility Issue**: Create blood requests and issue compatible available units automatically using ABO/Rh compatibility rules.

## Team Members

- Member 1: `[Full Name]` — `[Student ID]`
- Member 2: `[Full Name]` — `[Student ID]`
- Member 3: `[Full Name]` — `[Student ID]`
