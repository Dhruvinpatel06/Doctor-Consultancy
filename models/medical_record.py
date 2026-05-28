"""
models/medical_record.py
────────────────────────
Data Access Layer for the MEDICAL_RECORD table.
Records are created atomically inside prescription.create_full_prescription().
This module handles read operations only.
"""

from database.connection import execute_query, execute_query_one


def get_records_by_patient(patient_id: str) -> list:
    """
    Return all medical records for a patient with appointment and doctor details.
    Ordered most-recent first.
    """
    return execute_query(
        """SELECT
               mr.record_id,
               mr.diagnosis,
               mr.treatment,
               mr.record_date,
               mr.appointment_id,
               a.initial_complaint,
               a.initial_patient_type,
               a.vitals_spo2,
               a.vitals_bp,
               a.vitals_weight,
               d.name          AS doctor_name,
               d.specialization
           FROM MEDICAL_RECORD mr
           JOIN APPOINTMENT a ON mr.appointment_id = a.appointment_id
           JOIN DOCTOR      d ON a.doctor_id        = d.doctor_id
           WHERE mr.patient_id = :pid
           ORDER BY mr.record_id ASC""",
        {"pid": patient_id}
    )


def get_record_by_id(record_id: str) -> dict:
    """Fetch a single medical record by PK. Returns dict or None."""
    return execute_query_one(
        """SELECT
               mr.record_id,
               mr.diagnosis,
               mr.treatment,
               mr.record_date,
               mr.patient_id,
               mr.appointment_id
           FROM MEDICAL_RECORD mr
           WHERE mr.record_id = :rid""",
        {"rid": record_id}
    )


def get_records_by_appointment(appointment_id: str) -> dict:
    """Return the medical record for a specific appointment. Returns dict or None."""
    return execute_query_one(
        """SELECT record_id, diagnosis, treatment, record_date, patient_id
           FROM MEDICAL_RECORD
           WHERE appointment_id = :aid""",
        {"aid": appointment_id}
    )
