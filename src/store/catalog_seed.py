"""Default catalog seed data (used only when the DB is empty)."""

from __future__ import annotations

from typing import Any

DEFAULT_DEPARTMENTS: list[dict[str, Any]] = [
    {
        "name": "General Medicine",
        "description": "Primary care for common illnesses including fever, cold, flu, headaches, and general health concerns.",
        "location": "Block C, 1st Floor, Lakshmi Multispeciality Hospital",
        "hours": "Monday–Saturday 8:00 AM–6:00 PM IST",
        "phone": "+91 22 4012 1000",
    },
    {
        "name": "Cardiology",
        "description": "Heart and vascular care including diagnostics, treatment, and cardiac rehabilitation.",
        "location": "Block A, 3rd Floor, Lakshmi Multispeciality Hospital",
        "hours": "Monday–Friday 9:00 AM–6:00 PM IST",
        "phone": "+91 22 4012 1001",
    },
    {
        "name": "Orthopedics",
        "description": "Bone, joint, and muscle care including surgery, physiotherapy referrals, and sports medicine.",
        "location": "Block B, 2nd Floor, Lakshmi Multispeciality Hospital",
        "hours": "Monday–Friday 9:00 AM–5:00 PM IST",
        "phone": "+91 22 4012 1002",
    },
    {
        "name": "Pediatrics",
        "description": "Primary and specialty care for children from birth through adolescence.",
        "location": "Block C, Ground Floor, Lakshmi Multispeciality Hospital",
        "hours": "Monday–Saturday 8:00 AM–6:00 PM IST",
        "phone": "+91 22 4012 1003",
    },
    {
        "name": "Neurology",
        "description": "Diagnosis and treatment of brain, spine, and nervous system conditions.",
        "location": "Block A, 4th Floor, Lakshmi Multispeciality Hospital",
        "hours": "Monday–Friday 9:00 AM–5:00 PM IST",
        "phone": "+91 22 4012 1004",
    },
    {
        "name": "Dermatology",
        "description": "Medical and cosmetic skin care, mole checks, and dermatologic procedures.",
        "location": "Block B, 1st Floor, Lakshmi Multispeciality Hospital",
        "hours": "Monday–Friday 9:00 AM–5:30 PM IST",
        "phone": "+91 22 4012 1005",
    },
    {
        "name": "Emergency",
        "description": "24-hour emergency and trauma care. Walk-ins welcome for urgent medical needs.",
        "location": "Main Entrance, Ground Floor, Lakshmi Multispeciality Hospital",
        "hours": "Open 24 hours, 7 days a week (IST)",
        "phone": "+91 22 4012 1091",
    },
]

DEFAULT_DOCTORS: list[dict[str, Any]] = [
    {
        "id": "dr-khan",
        "name": "Dr. Rahul Khan",
        "specialty": "General Medicine",
        "department": "General Medicine",
        "bio": "Primary care physician treating fever, cold, flu, headaches, body aches, and routine illnesses.",
        "symptoms": ["headache", "fever", "cold", "cough", "flu", "body ache", "sore throat", "weakness", "nausea"],
        "available_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday"],
    },
    {
        "id": "dr-sharma",
        "name": "Dr. Ananya Sharma",
        "specialty": "Cardiology",
        "department": "Cardiology",
        "bio": "Senior cardiologist with 15 years of experience in heart disease prevention, angioplasty, and cardiac rehabilitation.",
        "available_days": ["monday", "tuesday", "wednesday", "thursday", "friday"],
    },
    {
        "id": "dr-reddy",
        "name": "Dr. Vikram Reddy",
        "specialty": "Orthopedics",
        "department": "Orthopedics",
        "bio": "Specialises in sports injuries, joint replacement, and musculoskeletal rehabilitation.",
        "available_days": ["monday", "wednesday", "friday"],
    },
    {
        "id": "dr-nair",
        "name": "Dr. Priya Nair",
        "specialty": "Pediatrics",
        "department": "Pediatrics",
        "bio": "Caring for infants, children, and adolescents with a focus on preventive wellness and vaccinations.",
        "available_days": ["tuesday", "wednesday", "thursday", "friday"],
    },
    {
        "id": "dr-mehta",
        "name": "Dr. Arjun Mehta",
        "specialty": "Neurology",
        "department": "Neurology",
        "bio": "Expert in headaches, epilepsy, stroke recovery, and neurological disorders.",
        "available_days": ["monday", "tuesday", "thursday"],
    },
    {
        "id": "dr-iyer",
        "name": "Dr. Kavita Iyer",
        "specialty": "Dermatology",
        "department": "Dermatology",
        "bio": "Treats skin conditions, performs screenings, and offers cosmetic dermatology services.",
        "available_days": ["monday", "tuesday", "wednesday", "thursday", "friday"],
    },
]
