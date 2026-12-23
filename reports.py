import csv
from datetime import datetime
import os
from config import BLOOD_GROUPS, LOG_PATH


def log_action(msg, path=LOG_PATH):
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}\n")
    except OSError:
        pass


def read_recent_logs(limit=6, path=LOG_PATH):
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return "".join(f.readlines()[-limit:]).strip()


def stock_summary(db):
    counts = {bg: 0 for bg in BLOOD_GROUPS}
    with db.connect() as conn:
        for r in conn.execute("SELECT blood_group, COUNT(*) AS n FROM blood_units WHERE status='Available' GROUP BY blood_group"):
            if r["blood_group"] in counts:
                counts[r["blood_group"]] = r["n"]
    return counts


def export_stock_csv(units, filepath="stock_report.csv"):
    try:
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["unit_id", "blood_group", "volume_ml", "collected_date", "status", "donor_name"])
            w.writeheader()
            w.writerows(units)
        log_action(f"Exported {filepath}")
        return True, filepath
    except OSError as err:
        return False, str(err)
