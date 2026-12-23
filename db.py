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


def log_action(msg, path="activity.log"):
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}\n")
    except OSError:
        pass


def check_donor(name, group, phone, age):
    name = name.strip().title()
    digits = "".join(c for c in phone.strip() if c.isdigit())
    if len(name) < 2:
        return None, "Name must be at least 2 characters."
    if group not in BLOOD_GROUPS:
        return None, "Invalid blood group."
    if not (7 <= len(digits) <= 15) or digits[:2] == "00":
        return None, "Phone must be 7-15 digits without leading '00'."
    if not (18 <= age <= 65):
        return None, "Donor age must be 18 to 65."
    return (name, group, digits, int(age)), ""


class BloodBankDB:
    def __init__(self, db_path="crimsoncore.db"):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _conn(self):
        c = sqlite3.connect(self.db_path)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def _run(self, fn, ok_msg):
        try:
            with self._conn() as c:
                res = fn(c)
            return True, res or ok_msg
        except sqlite3.IntegrityError:
            return False, "Duplicate or conflicting record."
        except sqlite3.Error as e:
            return False, f"Database error: {e}"

    def _init_db(self):
        with self._conn() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS donors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    blood_group TEXT NOT NULL,
                    phone TEXT UNIQUE NOT NULL,
                    age INTEGER NOT NULL,
                    last_donation TEXT
                );
                CREATE TABLE IF NOT EXISTS blood_units (
                    unit_id TEXT PRIMARY KEY,
                    donor_id INTEGER REFERENCES donors(id) ON DELETE SET NULL,
                    blood_group TEXT NOT NULL,
                    volume_ml INTEGER NOT NULL,
                    collected_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Available'
                );
                CREATE TABLE IF NOT EXISTS requests (
                    req_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patient_name TEXT NOT NULL,
                    blood_group TEXT NOT NULL,
                    units_needed INTEGER NOT NULL,
                    hospital TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending',
                    created_at TEXT NOT NULL
                );
            """)

    def seed_sample_data(self):
        with self._conn() as c:
            if c.execute("SELECT COUNT(*) FROM donors").fetchone()[0]:
                return False
            c.executemany(
                "INSERT INTO donors (full_name, blood_group, phone, age, last_donation) VALUES (?, ?, ?, ?, ?)",
                [
                    ("Sara Mansour", "O-", "0551023491", 27, "2026-10-12"),
                    ("Omar Khaled", "A+", "0558841203", 31, "2026-11-04"),
                    ("Lina Haddad", "B+", "0504498122", 24, "2026-11-18"),
                    ("Tariq Nasser", "AB+", "0569912340", 35, "2026-12-01"),
                ],
            )
            c.executemany(
                "INSERT INTO blood_units (unit_id, donor_id, blood_group, volume_ml, collected_date, status) VALUES (?, ?, ?, ?, ?, 'Available')",
                [
                    ("CC-1001", 1, "O-", 450, "2026-12-10"),
                    ("CC-1002", 2, "A+", 450, "2026-12-12"),
                    ("CC-1003", 2, "A+", 350, "2026-12-15"),
                    ("CC-1004", 3, "B+", 450, "2026-12-16"),
                    ("CC-1005", 4, "AB+", 450, "2026-12-18"),
                ],
            )
            c.execute(
                "INSERT INTO requests (patient_name, blood_group, units_needed, hospital, status, created_at) VALUES (?, ?, ?, ?, 'Pending', ?)",
                ("Youssef Ali", "A+", 1, "Central General Hospital", str(date.today())),
            )
        log_action("Loaded sample data")
        return True

    def add_donor(self, name, group, phone, age, last_donation=""):
        data, err = check_donor(name, group, phone, age)
        if err:
            return False, err

        def op(c):
            phones = {r["phone"] for r in c.execute("SELECT phone FROM donors")}
            if data[2] in phones:
                raise sqlite3.IntegrityError()
            c.execute(
                "INSERT INTO donors (full_name, blood_group, phone, age, last_donation) VALUES (?, ?, ?, ?, ?)",
                (*data, last_donation or None),
            )

        ok, msg = self._run(op, f"Donor {data[0]} registered.")
        if ok:
            log_action(f"Added donor {data[0]} ({group})")
        return ok, ("Phone number already exists." if not ok and "Duplicate" in msg else msg)

    def get_donors(self, search=""):
        q = f"%{search.strip()}%"
        with self._conn() as c:
            sql = "SELECT * FROM donors" + (" WHERE full_name LIKE ? OR phone LIKE ? OR blood_group LIKE ?" if search.strip() else "") + " ORDER BY id DESC"
            rows = c.execute(sql, (q, q, q) if search.strip() else ()).fetchall()
        return [dict(r) for r in rows]

    def update_donor(self, donor_id, name, group, phone, age):
        data, err = check_donor(name, group, phone, age)
        if err:
            return False, err
        ok, msg = self._run(
            lambda c: c.execute(
                "UPDATE donors SET full_name=?, blood_group=?, phone=?, age=? WHERE id=?",
                (*data, donor_id),
            ),
            "Donor updated.",
        )
        if ok:
            log_action(f"Updated donor #{donor_id}")
        return ok, msg

    def delete_donor(self, donor_id):
        ok, msg = self._run(lambda c: c.execute("DELETE FROM donors WHERE id=?", (donor_id,)), "Donor removed.")
        if ok:
            log_action(f"Deleted donor #{donor_id}")
        return ok, msg

    def add_unit(self, unit_id, donor_id, group, volume_ml, collected_date):
        code = unit_id.strip().upper()
        if len(code) < 3 or group not in BLOOD_GROUPS or not (100 <= volume_ml <= 600):
            return False, "Check unit ID (min 3 chars), blood group, and volume (100-600 ml)."
        ok, msg = self._run(
            lambda c: c.execute(
                "INSERT INTO blood_units (unit_id, donor_id, blood_group, volume_ml, collected_date, status) VALUES (?, ?, ?, ?, ?, 'Available')",
                (code, donor_id, group, int(volume_ml), str(collected_date)),
            ),
            f"Unit {code} added.",
        )
        if ok:
            log_action(f"Logged unit {code} ({group}, {volume_ml} ml)")
        return ok, msg

    def get_units(self, group="All", status="All"):
        conds, params = [], []
        if group != "All":
            conds.append("u.blood_group = ?")
            params.append(group)
        if status != "All":
            conds.append("u.status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(conds)}" if conds else ""
        sql = f"""
            SELECT u.unit_id, u.blood_group, u.volume_ml, u.collected_date, u.status,
                   COALESCE(d.full_name, 'External') AS donor_name
            FROM blood_units u LEFT JOIN donors d ON u.donor_id = d.id
            {where} ORDER BY u.collected_date DESC, u.unit_id DESC
        """
        with self._conn() as c:
            return [dict(r) for r in c.execute(sql, params).fetchall()]

    def update_unit_status(self, unit_id, status):
        if status not in UNIT_STATUSES:
            return False, "Invalid status."
        ok, msg = self._run(
            lambda c: c.execute("UPDATE blood_units SET status=? WHERE unit_id=?", (status, unit_id)),
            f"Unit {unit_id} marked {status}.",
        )
        if ok:
            log_action(f"Unit {unit_id} -> {status}")
        return ok, msg

    def delete_unit(self, unit_id):
        ok, msg = self._run(lambda c: c.execute("DELETE FROM blood_units WHERE unit_id=?", (unit_id,)), f"Unit {unit_id} deleted.")
        if ok:
            log_action(f"Deleted unit {unit_id}")
        return ok, msg

    def create_request(self, patient, group, units_needed, hospital):
        patient, hospital = patient.strip().title(), hospital.strip()
        if len(patient) < 2 or len(hospital) < 2 or group not in BLOOD_GROUPS or not (1 <= units_needed <= 20):
            return False, "Enter valid patient, hospital, blood group, and units (1-20)."
        ok, msg = self._run(
            lambda c: c.execute(
                "INSERT INTO requests (patient_name, blood_group, units_needed, hospital, status, created_at) VALUES (?, ?, ?, ?, 'Pending', ?)",
                (patient, group, int(units_needed), hospital, str(date.today())),
            ),
            "Request created.",
        )
        if ok:
            log_action(f"Request for {patient} ({units_needed}x {group})")
        return ok, msg

    def get_requests(self):
        with self._conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM requests ORDER BY req_id DESC").fetchall()]

    def issue_request(self, req_id):
        try:
            with self._conn() as c:
                req = c.execute("SELECT * FROM requests WHERE req_id=?", (req_id,)).fetchone()
                if not req or req["status"] == "Fulfilled":
                    return False, "Request not found or already fulfilled."
                allowed = COMPATIBILITY.get(req["blood_group"], ())
                marks = ",".join("?" for _ in allowed)
                bags = c.execute(
                    f"SELECT unit_id FROM blood_units WHERE status='Available' AND blood_group IN ({marks}) "
                    "ORDER BY CASE WHEN blood_group=? THEN 0 ELSE 1 END, collected_date ASC",
                    (*allowed, req["blood_group"]),
                ).fetchall()
                if len(bags) < req["units_needed"]:
                    return False, f"Not enough compatible units ({len(bags)}/{req['units_needed']} available)."
                picked, i = [], 0
                while i < req["units_needed"]:
                    picked.append(bags[i]["unit_id"])
                    i += 1
                for uid in picked:
                    c.execute("UPDATE blood_units SET status='Issued' WHERE unit_id=?", (uid,))
                c.execute("UPDATE requests SET status='Fulfilled' WHERE req_id=?", (req_id,))
            log_action(f"Fulfilled request #{req_id}: {', '.join(picked)}")
            return True, f"Issued: {', '.join(picked)}"
        except sqlite3.Error as e:
            return False, f"Database error: {e}"

    def delete_request(self, req_id):
        ok, msg = self._run(lambda c: c.execute("DELETE FROM requests WHERE req_id=?", (req_id,)), "Request deleted.")
        if ok:
            log_action(f"Deleted request #{req_id}")
        return ok, msg

    def stock_summary(self):
        counts = {bg: 0 for bg in BLOOD_GROUPS}
        with self._conn() as c:
            for r in c.execute("SELECT blood_group, COUNT(*) AS n FROM blood_units WHERE status='Available' GROUP BY blood_group"):
                if r["blood_group"] in counts:
                    counts[r["blood_group"]] = r["n"]
        return counts

    def export_stock_csv(self, filepath="stock_report.csv"):
        units = self.get_units()
        try:
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["unit_id", "blood_group", "volume_ml", "collected_date", "status", "donor_name"])
                w.writeheader()
                w.writerows(units)
            log_action(f"Exported {filepath}")
            return True, filepath
        except OSError as e:
            return False, str(e)
