from config import BLOOD_GROUPS, UNIT_STATUSES


def validate_donor(name, group, phone, age):
    name = name.strip().title()
    digits = "".join(c for c in phone.strip() if c.isdigit())
    if len(name) < 2:
        return None, "Name must be at least 2 characters."
    if group not in BLOOD_GROUPS:
        return None, "Invalid blood group."
    if not (7 <= len(digits) <= 15) or digits[:2] == "00":
        return None, "Phone must be 7-15 digits without leading '00'."
    if not (18 <= age <= 65):
        return None, "Donor age must be between 18 and 65."
    return (name, group, digits, int(age)), ""


def validate_unit(unit_id, group, volume_ml):
    code = unit_id.strip().upper()
    if len(code) < 3 or group not in BLOOD_GROUPS or not (100 <= volume_ml <= 600):
        return None, "Check unit ID (min 3 chars), blood group, and volume (100-600 ml)."
    return (code, group, int(volume_ml)), ""


def validate_request(patient, group, units_needed, hospital):
    patient, hospital = patient.strip().title(), hospital.strip()
    if len(patient) < 2 or len(hospital) < 2 or group not in BLOOD_GROUPS or not (1 <= units_needed <= 20):
        return None, "Enter valid patient, hospital, blood group, and units (1-20)."
    return (patient, group, int(units_needed), hospital), ""


def validate_status(status):
    return status in UNIT_STATUSES
