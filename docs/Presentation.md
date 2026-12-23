# CrimsonCore — Blood Bank Management System
## Project Presentation Outline (IT301)

**Presenter:** Omar Youssef (`2124007`)  
**Instructor:** Dr. Ahmed Ali Mohammed Warad  

---

### Slide 1: Title
- **CrimsonCore — Blood Bank Management System**
- IT301 – Advanced Programming Tools (2026–2027)
- Omar Youssef (`2124007`)

### Slide 2: Problem Overview
- Clinics need fast visibility into blood stock levels by blood group.
- Manual tracking risks duplicate donor entries, invalid donor ages, and incompatible blood issuing.

### Slide 3: Proposed Solution
- A lightweight Python + SQLite + Streamlit web application.
- Enforces donor eligibility, tracks blood units, automates ABO/Rh compatibility matching, and exports CSV reports.

### Slide 4: System Features
1. **Overview Dashboard**: Live unit counts, total volume (ml), low-stock alerts (`< 2` units), blood group bar chart, recent activity log.
2. **Donor Directory**: Register, search (name/phone/group), update, and delete donors.
3. **Blood Stock**: Log units linked to donors, filter by blood group and status, update status (`Available`, `Issued`, `Expired`).
4. **Hospital Requests**: Create requests and issue compatible available units automatically.
5. **CSV Export**: One-click export of current stock to `stock_report.csv`.

### Slide 5: Technologies Used
- **Language:** Python 3.13
- **GUI:** Streamlit
- **Database:** SQLite3 (`schema.sql`, parameterized queries)
- **File Handling:** `csv` (`sample_donors.csv`, `stock_report.csv`) & `activity.log`
- **Version Control:** Git & GitHub

### Slide 6: Architecture
- Modular structure: `config.py`, `database.py`, `validators.py`, `services.py`, `reports.py`, `main.py`, `schema.sql`.
- Separation between UI (`main.py`), business logic (`services.py`), validation (`validators.py`), and persistence (`database.py`).

### Slide 7: Database Design
- **donors**: `id` (PK), `full_name`, `blood_group`, `phone` (UNIQUE), `age`, `last_donation`
- **blood_units**: `unit_id` (PK), `donor_id` (FK -> `donors.id`), `blood_group`, `volume_ml`, `collected_date`, `status`
- **requests**: `req_id` (PK), `patient_name`, `blood_group`, `units_needed`, `hospital`, `status`, `created_at`

### Slide 8: Live Demo Flow
1. Start app (`streamlit run main.py`) -> Overview dashboard.
2. Register a new donor (and test invalid age/duplicate phone).
3. Search, update, and delete a donor.
4. Log a blood unit and filter stock.
5. Create a hospital request and click **Issue Compatible Blood**.
6. Export CSV report.

### Slide 9: Conclusion & Future Work
- **Summary:** Meets all IT301 programming, database, validation, and GUI requirements cleanly.
- **Future Work:** Role-based login, expiry-date reminders, and multi-branch PostgreSQL support.
