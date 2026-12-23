from contextlib import contextmanager
import csv
import sqlite3
from datetime import date, datetime

BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
UNIT_STATUSES = ("Available", "Issued", "Expired")

COMPATIBILITY = {
    "O-": ("O-",),
    "O+": ("O-", "O+"),
    "A-": ("O-", "A-"),
    "A+": ("O-", "O+", "A-", "A+"),
    "B-": ("O-", "B-"),
    "B+": ("O-", "O+", "B-", "B+"),
    "AB-": ("O-", "A-", "B-", "AB-"),
    "AB+": BLOOD_GROUPS,
}


def clean_phone(raw_phone):
    digits = "".join(ch for ch in raw_phone.strip() if ch.isdigit())
    return digits


def validate_donor_input(name, blood_group, phone, age):
    errors = []
    cleaned_name = name.strip()
    cleaned_phone = clean_phone(phone)

    if len(cleaned_name) < 2:
        errors.append("Donor name must be at least 2 characters.")
    if blood_group not in BLOOD_GROUPS:
        errors.append("Select a valid blood group.")
    if len(cleaned_phone) < 7 or len(cleaned_phone) > 15:
        errors.append("Phone number must contain 7 to 15 digits.")
    elif cleaned_phone[:2] == "00":
        errors.append("Enter local or standard format without leading '00'.")

    if age < 18 or age > 65:
        errors.append("Donor age must be between 18 and 65.")

    return errors, cleaned_name.title(), cleaned_phone


def log_action(message, log_file="activity.log"):
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{stamp}] {message}\n")
    except OSError:
        pass


class BloodBankDB:
    def __init__(self, db_path="crimsoncore.db"):
        self.db_path = db_path
        self.init_tables()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_tables(self):
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS donors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    blood_group TEXT NOT NULL,
                    phone TEXT UNIQUE NOT NULL,
                    age INTEGER NOT NULL,
                    last_donation TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS blood_units (
                    unit_id TEXT PRIMARY KEY,
                    donor_id INTEGER,
                    blood_group TEXT NOT NULL,
                    volume_ml INTEGER NOT NULL,
                    collected_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Available',
                    FOREIGN KEY (donor_id) REFERENCES donors(id) ON DELETE SET NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS requests (
                    req_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patient_name TEXT NOT NULL,
                    blood_group TEXT NOT NULL,
                    units_needed INTEGER NOT NULL,
                    hospital TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending',
                    created_at TEXT NOT NULL
                )
                """
            )

    def seed_sample_data(self):
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM donors").fetchone()[0]
            if count > 0:
                return False

            sample_donors = [
                ("Sara Mansour", "O-", "0551023491", 27, "2026-10-12"),
                ("Omar Khaled", "A+", "0558841203", 31, "2026-11-04"),
                ("Lina Haddad", "B+", "0504498122", 24, "2026-11-18"),
                ("Tariq Nasser", "AB+", "0569912340", 35, "2026-12-01"),
            ]
            conn.executemany(
                "INSERT INTO donors (full_name, blood_group, phone, age, last_donation) VALUES (?, ?, ?, ?, ?)",
                sample_donors,
            )

            sample_units = [
                ("CC-1001", 1, "O-", 450, "2026-12-10", "Available"),
                ("CC-1002", 2, "A+", 450, "2026-12-12", "Available"),
                ("CC-1003", 2, "A+", 350, "2026-12-15", "Available"),
                ("CC-1004", 3, "B+", 450, "2026-12-16", "Available"),
                ("CC-1005", 4, "AB+", 450, "2026-12-18", "Available"),
            ]
            conn.executemany(
                "INSERT INTO blood_units (unit_id, donor_id, blood_group, volume_ml, collected_date, status) VALUES (?, ?, ?, ?, ?, ?)",
                sample_units,
            )

            conn.execute(
                "INSERT INTO requests (patient_name, blood_group, units_needed, hospital, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                ("Youssef Ali", "A+", 1, "Central General Hospital", "Pending", str(date.today())),
            )
        log_action("Loaded sample data")
        return True

    def add_donor(self, name, blood_group, phone, age, last_donation=""):
        errors, clean_name, cleaned_phone = validate_donor_input(name, blood_group, phone, age)
        if errors:
            return False, " ".join(errors)

        try:
            with self._connect() as conn:
                existing = {row["phone"] for row in conn.execute("SELECT phone FROM donors")}
                if cleaned_phone in existing:
                    return False, "A donor with this phone number already exists."
                conn.execute(
                    "INSERT INTO donors (full_name, blood_group, phone, age, last_donation) VALUES (?, ?, ?, ?, ?)",
                    (clean_name, blood_group, cleaned_phone, int(age), last_donation or None),
                )
            log_action(f"Added donor {clean_name} ({blood_group})")
            return True, f"Donor {clean_name} registered."
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def get_donors(self, search=""):
        q = f"%{search.strip()}%"
        with self._connect() as conn:
            if search.strip():
                rows = conn.execute(
                    """
                    SELECT * FROM donors
                    WHERE full_name LIKE ? OR phone LIKE ? OR blood_group LIKE ?
                    ORDER BY id DESC
                    """,
                    (q, q, q),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM donors ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

    def update_donor(self, donor_id, name, blood_group, phone, age):
        errors, clean_name, cleaned_phone = validate_donor_input(name, blood_group, phone, age)
        if errors:
            return False, " ".join(errors)

        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    UPDATE donors
                    SET full_name = ?, blood_group = ?, phone = ?, age = ?
                    WHERE id = ?
                    """,
                    (clean_name, blood_group, cleaned_phone, int(age), donor_id),
                )
            log_action(f"Updated donor #{donor_id}")
            return True, "Donor updated."
        except sqlite3.IntegrityError:
            return False, "Phone number belongs to another donor."
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def delete_donor(self, donor_id):
        try:
            with self._connect() as conn:
                conn.execute("DELETE FROM donors WHERE id = ?", (donor_id,))
            log_action(f"Deleted donor #{donor_id}")
            return True, "Donor removed."
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def add_unit(self, unit_id, donor_id, blood_group, volume_ml, collected_date):
        code = unit_id.strip().upper()
        if not code or len(code) < 3:
            return False, "Unit ID must be at least 3 characters (e.g. CC-1006)."
        if blood_group not in BLOOD_GROUPS:
            return False, "Invalid blood group."
        if volume_ml < 100 or volume_ml > 600:
            return False, "Volume must be between 100 ml and 600 ml."

        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO blood_units (unit_id, donor_id, blood_group, volume_ml, collected_date, status)
                    VALUES (?, ?, ?, ?, ?, 'Available')
                    """,
                    (code, donor_id, blood_group, int(volume_ml), str(collected_date)),
                )
            log_action(f"Logged blood unit {code} ({blood_group}, {volume_ml} ml)")
            return True, f"Unit {code} added to stock."
        except sqlite3.IntegrityError:
            return False, f"Unit ID '{code}' already exists."
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def get_units(self, blood_group="All", status="All"):
        clauses = []
        params = []
        if blood_group != "All":
            clauses.append("u.blood_group = ?")
            params.append(blood_group)
        if status != "All":
            clauses.append("u.status = ?")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT u.unit_id, u.blood_group, u.volume_ml, u.collected_date, u.status,
                   COALESCE(d.full_name, 'External') AS donor_name
            FROM blood_units u
            LEFT JOIN donors d ON u.donor_id = d.id
            {where_sql}
            ORDER BY u.collected_date DESC, u.unit_id DESC
        """
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def update_unit_status(self, unit_id, new_status):
        if new_status not in UNIT_STATUSES:
            return False, "Invalid status."
        try:
            with self._connect() as conn:
                conn.execute(
                    "UPDATE blood_units SET status = ? WHERE unit_id = ?",
                    (new_status, unit_id),
                )
            log_action(f"Updated unit {unit_id} -> {new_status}")
            return True, f"Unit {unit_id} marked {new_status}."
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def delete_unit(self, unit_id):
        try:
            with self._connect() as conn:
                conn.execute("DELETE FROM blood_units WHERE unit_id = ?", (unit_id,))
            log_action(f"Deleted unit {unit_id}")
            return True, f"Unit {unit_id} deleted."
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def create_request(self, patient_name, blood_group, units_needed, hospital):
        patient = patient_name.strip().title()
        hosp = hospital.strip()
        if len(patient) < 2 or len(hosp) < 2:
            return False, "Patient name and hospital are required."
        if blood_group not in BLOOD_GROUPS:
            return False, "Invalid blood group."
        if units_needed < 1 or units_needed > 20:
            return False, "Units needed must be between 1 and 20."

        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO requests (patient_name, blood_group, units_needed, hospital, status, created_at)
                    VALUES (?, ?, ?, ?, 'Pending', ?)
                    """,
                    (patient, blood_group, int(units_needed), hosp, str(date.today())),
                )
            log_action(f"Created request for {patient} ({units_needed}x {blood_group})")
            return True, "Request created."
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def get_requests(self):
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM requests ORDER BY req_id DESC").fetchall()
        return [dict(r) for r in rows]

    def issue_request(self, req_id):
        try:
            with self._connect() as conn:
                req = conn.execute("SELECT * FROM requests WHERE req_id = ?", (req_id,)).fetchone()
                if not req:
                    return False, "Request not found."
                if req["status"] == "Fulfilled":
                    return False, "Request is already fulfilled."

                allowed = COMPATIBILITY.get(req["blood_group"], ())
                placeholders = ",".join("?" for _ in allowed)
                candidates = conn.execute(
                    f"""
                    SELECT unit_id, blood_group FROM blood_units
                    WHERE status = 'Available' AND blood_group IN ({placeholders})
                    ORDER BY CASE WHEN blood_group = ? THEN 0 ELSE 1 END, collected_date ASC
                    """,
                    (*allowed, req["blood_group"]),
                ).fetchall()

                needed = req["units_needed"]
                if len(candidates) < needed:
                    return False, f"Not enough compatible units ({len(candidates)}/{needed} available)."

                allocated = []
                idx = 0
                while idx < needed:
                    allocated.append(candidates[idx]["unit_id"])
                    idx += 1

                for uid in allocated:
                    conn.execute("UPDATE blood_units SET status = 'Issued' WHERE unit_id = ?", (uid,))
                conn.execute("UPDATE requests SET status = 'Fulfilled' WHERE req_id = ?", (req_id,))

            log_action(f"Fulfilled request #{req_id} with units {', '.join(allocated)}")
            return True, f"Issued {len(allocated)} unit(s): {', '.join(allocated)}"
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def delete_request(self, req_id):
        try:
            with self._connect() as conn:
                conn.execute("DELETE FROM requests WHERE req_id = ?", (req_id,))
            log_action(f"Deleted request #{req_id}")
            return True, "Request deleted."
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def stock_summary(self):
        counts = {bg: 0 for bg in BLOOD_GROUPS}
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT blood_group, COUNT(*) AS total FROM blood_units WHERE status = 'Available' GROUP BY blood_group"
            ).fetchall()
        for row in rows:
            if row["blood_group"] in counts:
                counts[row["blood_group"]] = row["total"]
        return counts

    def export_stock_csv(self, filepath="stock_report.csv"):
        units = self.get_units()
        try:
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=["unit_id", "blood_group", "volume_ml", "collected_date", "status", "donor_name"],
                )
                writer.writeheader()
                writer.writerows(units)
            log_action(f"Exported stock report to {filepath}")
            return True, filepath
        except OSError as err:
            return False, str(err)
