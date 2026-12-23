# CrimsonCore — Blood Bank Management System
## Technical Report (IT301 – Advanced Programming Tools)

**Student:** Omar Youssef (`2124007`)  
**Instructor:** Dr. Ahmed Ali Mohammed Warad  
**Academic Year:** 2026–2027  

---

## 1. Introduction
CrimsonCore is a Python-based Blood Bank Management System with a Streamlit graphical interface and SQLite relational database. It supports donor registration, blood unit inventory tracking, compatibility-aware blood issuing, hospital request management, and CSV reporting.

## 2. Problem Statement
Manual spreadsheets or paper logs in small clinics and blood banks make it difficult to track available units per blood group, prevent duplicate donor registrations, enforce donor age limits, and verify ABO/Rh compatibility before issuing blood.

## 3. Project Objectives
1. Maintain accurate donor, blood unit, and hospital request records in a relational SQLite database.
2. Validate all user inputs (age 18–65, 7–15 digit phone, valid blood group, 100–600 ml unit volume).
3. Automate ABO/Rh compatibility matching when fulfilling hospital blood requests.
4. Provide a clean, responsive GUI for daily blood bank operations and CSV stock export.

## 4. Functional Requirements
- **FR1:** Register, search, update, and delete donors.
- **FR2:** Log collected blood units linked to donors, filter by blood group/status, update status, and delete units.
- **FR3:** Create hospital blood requests and fulfill them using compatible available units.
- **FR4:** Display live stock metrics, low-stock warnings (`< 2` units), blood group chart, activity log, and CSV export.

## 5. Non-Functional Requirements
- **Usability:** Clear navigation, inline validation messages, and readable tables.
- **Reliability:** Parameterized SQLite queries with transaction commit/rollback and foreign key constraints.
- **Portability:** Runs locally with Python 3.10+ and `streamlit` with zero external DB server setup.

## 6. System Architecture

```mermaid
flowchart LR
    UI["main.py (Streamlit GUI)"] --> SVC["services.py (BloodBankService)"]
    UI --> REP["reports.py (Stock Summary & CSV Export)"]
    SVC --> VAL["validators.py (Input Validation)"]
    SVC --> DB["database.py (SQLite Connection & Seeding)"]
    REP --> DB
    DB --> SQL[("crimsoncore.db (SQLite)")]
    CFG["config.py"] --> UI
    CFG --> SVC
    CFG --> VAL
    CFG --> DB
```

## 7. Use Case Diagram

```mermaid
flowchart TD
    Staff(["Blood Bank Staff"]) --> UC1["Manage Donors (CRUD & Search)"]
    Staff --> UC2["Manage Blood Stock (Log, Filter, Update Status)"]
    Staff --> UC3["Create & Fulfill Hospital Requests"]
    Staff --> UC4["View Overview Dashboard & Low-Stock Alerts"]
    Staff --> UC5["Export Stock Report (CSV)"]
```

## 8. Database Design (ER Diagram)

```mermaid
erDiagram
    DONORS ||--o{ BLOOD_UNITS : donates
    DONORS {
        int id PK
        string full_name
        string blood_group
        string phone UK
        int age
        string last_donation
    }
    BLOOD_UNITS {
        string unit_id PK
        int donor_id FK
        string blood_group
        int volume_ml
        string collected_date
        string status
    }
    REQUESTS {
        int req_id PK
        string patient_name
        string blood_group
        int units_needed
        string hospital
        string status
        string created_at
    }
```

## 9. Implementation Overview
- `config.py`: Constants (`BLOOD_GROUPS`, `UNIT_STATUSES`, `COMPATIBILITY`, file paths).
- `schema.sql`: SQLite table definitions (`donors`, `blood_units`, `requests`).
- `database.py`: `Database` class managing SQLite connections, schema initialization, and CSV seeding (`sample_donors.csv`).
- `validators.py`: Validation functions for donors, blood units, requests, and statuses.
- `services.py`: `BloodBankService` class implementing CRUD, search, and compatibility-based blood issuing.
- `reports.py`: Stock summary aggregation, CSV export, and `activity.log` handling.
- `main.py`: Streamlit GUI with 4 sections (`Overview`, `Donors`, `Blood Stock`, `Requests`).

## 10. Testing and Results
All core operations were verified via automated Python checks and headless Streamlit startup:
- Donor validation (rejects age `< 18` or `> 65`, rejects duplicate phone numbers).
- Blood unit logging and filtering by blood group and status.
- Compatible blood issuing (updates unit status to `Issued` and request status to `Fulfilled`).
- CSV export (`stock_report.csv`) and Streamlit HTTP health check (`200 ok`).

## 11. Challenges and Limitations
- Single-user local SQLite database (not intended for concurrent multi-hospital deployment without migrating to PostgreSQL/MySQL).
- No user authentication layer (assumed to run on a trusted clinic workstation).

## 12. Conclusion
CrimsonCore demonstrates modular Python design, data structures (tuples, sets, dictionaries, lists), file handling (SQLite, CSV, log file), input validation, exception handling, and a clean Streamlit GUI.
