"""
Seed the database with realistic sample complaints.

Run with:  python -m app.seed
(or it runs automatically from docker-compose via entrypoint.sh - see backend/Dockerfile)

These exist so the Dashboard isn't empty on a fresh checkout, and so the
Duplicate Complaint Detection feature has something to actually find: the
first seeded row below (Paracetamol, batch PCT-2405-118) is a near-duplicate
of `sample_data/complaint_email_particulates.txt`, which is meant to be
pasted/uploaded through the intake screen during a demo.
"""
from datetime import date

from app.database import SessionLocal, init_db
from app.models import (
    Complaint,
    ComplaintSource,
    ComplaintType,
    Severity,
    Priority,
    ComplaintStatus,
)

SEED_COMPLAINTS = [
    dict(
        complaint_source=ComplaintSource.DISTRIBUTOR_WHOLESALER,
        customer_name="Medico Distributors Pvt. Ltd.",
        product_name="Paracetamol 500mg Tablets",
        product_strength_grade="500mg Tablet",
        batch_lot_number="PCT-2405-118",
        manufacturing_date=date(2025, 3, 1),
        expiry_date=date(2027, 2, 28),
        quantity_affected=45.0,
        quantity_unit="kg",
        complaint_type=ComplaintType.PRODUCT_QUALITY,
        complaint_date=date(2026, 7, 10),
        description=(
            "Warehouse QA team observed dark particulate matter embedded in a small "
            "number of tablets from a single carton during routine visual inspection. "
            "Consignment quarantined pending investigation; no adverse events reported."
        ),
        initial_severity=Severity.MAJOR,
        priority=Priority.MEDIUM,
        status=ComplaintStatus.PENDING_TRIAGE,
    ),
    dict(
        complaint_source=ComplaintSource.CUSTOMER_PORTAL,
        customer_name="Wellness Retail Pharmacy Chain",
        product_name="Amoxicillin 250mg Capsules",
        product_strength_grade="250mg Capsule",
        batch_lot_number="AMX-2403-045",
        manufacturing_date=date(2025, 1, 15),
        expiry_date=date(2027, 1, 14),
        quantity_affected=5.0,
        quantity_unit="cartons",
        complaint_type=ComplaintType.PRODUCT_QUALITY,
        complaint_date=date(2026, 5, 22),
        description=(
            "Pharmacist noted inconsistent capsule shell coloring within the same "
            "strip - some capsules noticeably paler than others. No leakage or odor."
        ),
        initial_severity=Severity.MINOR,
        priority=Priority.LOW,
        status=ComplaintStatus.CLOSED,
    ),
    dict(
        complaint_source=ComplaintSource.DISTRIBUTOR_WHOLESALER,
        customer_name="Metro Pharma Distributors",
        product_name="Metformin 500mg Tablets",
        product_strength_grade="500mg Tablet",
        batch_lot_number="MET-2401-210",
        manufacturing_date=date(2024, 11, 5),
        expiry_date=date(2026, 11, 4),
        quantity_affected=200.0,
        quantity_unit="cartons",
        complaint_type=ComplaintType.PACKAGING_LABELING,
        complaint_date=date(2026, 3, 2),
        description=(
            "Outer carton printed with an incorrect batch number that did not match "
            "the batch printed on the blister foil. Product itself unaffected."
        ),
        initial_severity=Severity.MINOR,
        priority=Priority.LOW,
        status=ComplaintStatus.CLOSED,
    ),
    dict(
        complaint_source=ComplaintSource.REGULATORY_AUTHORITY,
        customer_name="State Drug Control Office",
        product_name="Ceftriaxone 1g Injection",
        product_strength_grade="1g/vial Injection",
        batch_lot_number="CEF-2402-077",
        manufacturing_date=date(2025, 2, 10),
        expiry_date=date(2027, 2, 9),
        quantity_affected=1200.0,
        quantity_unit="vials",
        complaint_type=ComplaintType.ADVERSE_EVENT,
        complaint_date=date(2026, 6, 18),
        description=(
            "Hospital pharmacy reported a suspected acute reaction shortly after "
            "reconstitution and administration of one vial, along with visible fine "
            "particulate in a second unopened vial from the same batch. Batch placed "
            "under market-action review."
        ),
        initial_severity=Severity.CRITICAL,
        priority=Priority.HIGH,
        status=ComplaintStatus.UNDER_INVESTIGATION,
    ),
    dict(
        complaint_source=ComplaintSource.DISTRIBUTOR_WHOLESALER,
        customer_name="Coastal Pharma Supply Co.",
        product_name="Ibuprofen 400mg Tablets",
        product_strength_grade="400mg Tablet",
        batch_lot_number="IBU-2312-033",
        manufacturing_date=date(2023, 12, 20),
        expiry_date=date(2025, 12, 19),
        quantity_affected=80.0,
        quantity_unit="cartons",
        complaint_type=ComplaintType.DELIVERY_LOGISTICS,
        complaint_date=date(2026, 1, 9),
        description=(
            "Distributor received stock with only 11 months of shelf life remaining "
            "against their standard 18-month minimum acceptance policy."
        ),
        initial_severity=Severity.MINOR,
        priority=Priority.LOW,
        status=ComplaintStatus.CLOSED,
    ),
    dict(
        complaint_source=ComplaintSource.DISTRIBUTOR_WHOLESALER,
        customer_name="Apex Healthcare Distributors",
        product_name="Azithromycin 500mg Tablets",
        product_strength_grade="500mg Tablet",
        batch_lot_number="AZI-2405-099",
        manufacturing_date=date(2025, 4, 2),
        expiry_date=date(2027, 4, 1),
        quantity_affected=60.0,
        quantity_unit="kg",
        complaint_type=ComplaintType.PRODUCT_QUALITY,
        complaint_date=date(2026, 6, 30),
        description=(
            "Distributor's incoming QC found several tablets chipping/crumbling at "
            "the edges during routine friability spot-checks on receipt."
        ),
        initial_severity=Severity.MAJOR,
        priority=Priority.MEDIUM,
        status=ComplaintStatus.CAPA_ASSIGNED,
    ),
    dict(
        complaint_source=ComplaintSource.CUSTOMER_PORTAL,
        customer_name="Riverside Community Pharmacy",
        product_name="Omeprazole 20mg Capsules",
        product_strength_grade="20mg Capsule",
        batch_lot_number="OMP-2403-150",
        manufacturing_date=date(2025, 3, 18),
        expiry_date=date(2027, 3, 17),
        quantity_affected=10.0,
        quantity_unit="cartons",
        complaint_type=ComplaintType.DELIVERY_LOGISTICS,
        complaint_date=date(2026, 2, 14),
        description=(
            "Two cartons arrived visibly crushed in transit with several strips "
            "damaged; requesting replacement stock."
        ),
        initial_severity=Severity.MINOR,
        priority=Priority.LOW,
        status=ComplaintStatus.CLOSED,
    ),
]


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(Complaint).count() > 0:
            print("Complaints table already has data - skipping seed.")
            return
        for data in SEED_COMPLAINTS:
            db.add(Complaint(**data))
        db.commit()
        print(f"Seeded {len(SEED_COMPLAINTS)} sample complaints.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
