from contextlib import contextmanager
import csv
from datetime import date
import os
import sqlite3
from config import DB_PATH, SAMPLE_CSV, SCHEMA_PATH


class Database:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self.init_tables()

    @contextmanager
    def connect(self):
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
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            schema = f.read()
        with self.connect() as conn:
            conn.executescript(schema)

    def seed_sample_data(self):
        with self.connect() as conn:
            if conn.execute("SELECT COUNT(*) FROM donors").fetchone()[0]:
                return False
            if os.path.exists(SAMPLE_CSV):
                with open(SAMPLE_CSV, "r", encoding="utf-8") as f:
                    rows = [
                        (r["full_name"], r["blood_group"], r["phone"], int(r["age"]), r["last_donation"])
                        for r in csv.DictReader(f)
                    ]
                conn.executemany(
                    "INSERT INTO donors (full_name, blood_group, phone, age, last_donation) VALUES (?, ?, ?, ?, ?)",
                    rows,
                )
            conn.executemany(
                "INSERT INTO blood_units (unit_id, donor_id, blood_group, volume_ml, collected_date, status) VALUES (?, ?, ?, ?, ?, 'Available')",
                [
                    ("CC-1001", 1, "O-", 450, "2026-12-10"),
                    ("CC-1002", 2, "A+", 450, "2026-12-12"),
                    ("CC-1003", 2, "A+", 350, "2026-12-15"),
                    ("CC-1004", 3, "B+", 450, "2026-12-16"),
                    ("CC-1005", 4, "AB+", 450, "2026-12-18"),
                ],
            )
            conn.execute(
                "INSERT INTO requests (patient_name, blood_group, units_needed, hospital, status, created_at) VALUES (?, ?, ?, ?, 'Pending', ?)",
                ("Youssef Ali", "A+", 1, "Central General Hospital", str(date.today())),
            )
        return True
