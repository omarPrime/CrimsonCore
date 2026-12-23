DB_PATH = "crimsoncore.db"
SCHEMA_PATH = "schema.sql"
SAMPLE_CSV = "sample_donors.csv"
LOG_PATH = "activity.log"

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
