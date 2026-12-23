from datetime import date
import sqlite3
from config import COMPATIBILITY
from models import BloodRequest, BloodUnit, Donor
from reports import log_action
from validators import validate_donor, validate_request, validate_status, validate_unit


class BloodBankService:
    def __init__(self, db):
        self.db = db

    def _exec(self, fn, ok_msg):
        try:
            with self.db.connect() as conn:
                res = fn(conn)
            return True, res or ok_msg
        except sqlite3.IntegrityError:
            return False, "Duplicate or conflicting record."
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def add_donor(self, name, group, phone, age, last_donation=""):
        data, err = validate_donor(name, group, phone, age)
        if err:
            return False, err
        donor = Donor(*data, last_donation=last_donation or "")

        def op(conn):
            phones = {r["phone"] for r in conn.execute("SELECT phone FROM donors")}
            if donor.phone in phones:
                raise sqlite3.IntegrityError()
            conn.execute(
                "INSERT INTO donors (full_name, blood_group, phone, age, last_donation) VALUES (?, ?, ?, ?, ?)",
                (donor.full_name, donor.blood_group, donor.phone, donor.age, donor.last_donation or None),
            )

        ok, msg = self._exec(op, f"Donor {donor.full_name} registered.")
        if ok:
            log_action(f"Added donor {donor.full_name} ({donor.blood_group})")
        return ok, ("Phone number already exists." if not ok and "Duplicate" in msg else msg)

    def get_donors(self, search=""):
        q = f"%{search.strip()}%"
        with self.db.connect() as conn:
            if search.strip():
                rows = conn.execute(
                    "SELECT * FROM donors WHERE full_name LIKE ? OR phone LIKE ? OR blood_group LIKE ? ORDER BY id DESC",
                    (q, q, q),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM donors ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

    def update_donor(self, donor_id, name, group, phone, age):
        data, err = validate_donor(name, group, phone, age)
        if err:
            return False, err
        ok, msg = self._exec(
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
        ok, msg = self._exec(lambda c: c.execute("DELETE FROM donors WHERE id=?", (donor_id,)), "Donor removed.")
        if ok:
            log_action(f"Deleted donor #{donor_id}")
        return ok, msg

    def add_unit(self, unit_id, donor_id, group, volume_ml, collected_date):
        data, err = validate_unit(unit_id, group, volume_ml)
        if err:
            return False, err
        unit = BloodUnit(unit_id=data[0], blood_group=data[1], volume_ml=data[2], collected_date=str(collected_date), donor_id=donor_id)
        ok, msg = self._exec(
            lambda c: c.execute(
                "INSERT INTO blood_units (unit_id, donor_id, blood_group, volume_ml, collected_date, status) VALUES (?, ?, ?, ?, ?, ?)",
                (unit.unit_id, unit.donor_id, unit.blood_group, unit.volume_ml, unit.collected_date, unit.status),
            ),
            f"Unit {unit.unit_id} added.",
        )
        if ok:
            log_action(f"Logged unit {unit.unit_id} ({unit.blood_group}, {unit.volume_ml} ml)")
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
        with self.db.connect() as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def update_unit_status(self, unit_id, status):
        if not validate_status(status):
            return False, "Invalid status."
        ok, msg = self._exec(
            lambda c: c.execute("UPDATE blood_units SET status=? WHERE unit_id=?", (status, unit_id)),
            f"Unit {unit_id} marked {status}.",
        )
        if ok:
            log_action(f"Unit {unit_id} -> {status}")
        return ok, msg

    def delete_unit(self, unit_id):
        ok, msg = self._exec(lambda c: c.execute("DELETE FROM blood_units WHERE unit_id=?", (unit_id,)), f"Unit {unit_id} deleted.")
        if ok:
            log_action(f"Deleted unit {unit_id}")
        return ok, msg

    def create_request(self, patient, group, units_needed, hospital):
        data, err = validate_request(patient, group, units_needed, hospital)
        if err:
            return False, err
        req = BloodRequest(*data, created_at=str(date.today()))
        ok, msg = self._exec(
            lambda c: c.execute(
                "INSERT INTO requests (patient_name, blood_group, units_needed, hospital, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (req.patient_name, req.blood_group, req.units_needed, req.hospital, req.status, req.created_at),
            ),
            "Request created.",
        )
        if ok:
            log_action(f"Request for {req.patient_name} ({req.units_needed}x {req.blood_group})")
        return ok, msg

    def get_requests(self):
        with self.db.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM requests ORDER BY req_id DESC").fetchall()]

    def issue_request(self, req_id):
        try:
            with self.db.connect() as conn:
                req = conn.execute("SELECT * FROM requests WHERE req_id=?", (req_id,)).fetchone()
                if not req or req["status"] == "Fulfilled":
                    return False, "Request not found or already fulfilled."
                allowed = COMPATIBILITY.get(req["blood_group"], ())
                marks = ",".join("?" for _ in allowed)
                bags = conn.execute(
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
                    conn.execute("UPDATE blood_units SET status='Issued' WHERE unit_id=?", (uid,))
                conn.execute("UPDATE requests SET status='Fulfilled' WHERE req_id=?", (req_id,))
            log_action(f"Fulfilled request #{req_id}: {', '.join(picked)}")
            return True, f"Issued: {', '.join(picked)}"
        except sqlite3.Error as err:
            return False, f"Database error: {err}"

    def delete_request(self, req_id):
        ok, msg = self._exec(lambda c: c.execute("DELETE FROM requests WHERE req_id=?", (req_id,)), "Request deleted.")
        if ok:
            log_action(f"Deleted request #{req_id}")
        return ok, msg
