import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "crimsoncore.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")
SAMPLE_CSV = os.path.join(BASE_DIR, "database", "sample_donors.csv")
LOG_PATH = os.path.join(BASE_DIR, "activity.log")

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
