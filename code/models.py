from dataclasses import dataclass
from typing import Optional


@dataclass
class Donor:
    full_name: str
    blood_group: str
    phone: str
    age: int
    last_donation: str = ""
    id: Optional[int] = None


@dataclass
class BloodUnit:
    unit_id: str
    blood_group: str
    volume_ml: int
    collected_date: str
    donor_id: Optional[int] = None
    status: str = "Available"


@dataclass
class BloodRequest:
    patient_name: str
    blood_group: str
    units_needed: int
    hospital: str
    status: str = "Pending"
    created_at: str = ""
    req_id: Optional[int] = None
