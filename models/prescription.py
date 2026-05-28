"""
models/prescription.py
──────────────────────
Data Access Layer for PRESCRIPTION, PRESCRIPTION_DETAIL, and the
atomic prescription creation that also writes MEDICAL_RECORD.

The critical function is create_full_prescription() which writes to
3 tables in a single atomic transaction — all succeed or all roll back.
"""

from database.connection import execute_query, execute_query_one, execute_transaction


def create_full_prescription(data: dict) -> str:
    """
    Atomically insert:
      1. PRESCRIPTION row
      2. N PRESCRIPTION_DETAIL rows (one per medicine)
      3. MEDICAL_RECORD row
      4. Update APPOINTMENT status to 'Completed'

    Args:
        data: {
            patient_id,
            doctor_id,
            appointment_id,
            diagnosis,
            treatment,
            medicines: [
                {
                    medicine_id,
                    quantity,
                    dosage_form,   # Tablet | Liquid | Injection | Other
                    dosage,
                    frequency,
                    duration_days
                },
                ...
            ]
        }

    Returns:
        prescription_id string e.g. 'PRE006'

    Raises:
        Exception on any DB error — full rollback guaranteed.
    """
    # Generate IDs before building the ops list
    presc_seq = execute_query_one("SELECT seq_prescription_id.NEXTVAL AS nxt FROM DUAL")
    rec_seq   = execute_query_one("SELECT seq_record_id.NEXTVAL AS nxt FROM DUAL")

    prescription_id = "PRE" + str(presc_seq["nxt"]).zfill(3)
    record_id       = "MRC" + str(rec_seq["nxt"]).zfill(3)

    ops = []

    # 1. PRESCRIPTION
    ops.append((
        """INSERT INTO PRESCRIPTION
           (prescription_id, prescription_date, patient_id, doctor_id, appointment_id)
           VALUES (:pid, SYSDATE, :patient_id, :doctor_id, :appt_id)""",
        {
            "pid":        prescription_id,
            "patient_id": data["patient_id"],
            "doctor_id":  data["doctor_id"],
            "appt_id":    data["appointment_id"],
        }
    ))

    # 2. PRESCRIPTION_DETAIL — one row per medicine
    for med in data["medicines"]:
        ops.append((
            """INSERT INTO PRESCRIPTION_DETAIL
               (prescription_id, medicine_id, quantity, dosage_form,
                dosage, frequency, duration_days)
               VALUES (:pid, :mid, :qty, :form, :dosage, :freq, :dur)""",
            {
                "pid":    prescription_id,
                "mid":    med["medicine_id"],
                "qty":    med["quantity"],
                "form":   med["dosage_form"],
                "dosage": med["dosage"],
                "freq":   med["frequency"],
                "dur":    med["duration_days"],
            }
        ))

    # 3. MEDICAL_RECORD
    ops.append((
        """INSERT INTO MEDICAL_RECORD
           (record_id, diagnosis, treatment, record_date, patient_id, appointment_id)
           VALUES (:rid, :diagnosis, :treatment, SYSDATE, :patient_id, :appt_id)""",
        {
            "rid":        record_id,
            "diagnosis":  data["diagnosis"],
            "treatment":  data["treatment"],
            "patient_id": data["patient_id"],
            "appt_id":    data["appointment_id"],
        }
    ))

    # 4. Mark appointment Completed
    ops.append((
        "UPDATE APPOINTMENT SET status = 'Completed' WHERE appointment_id = :aid",
        {"aid": data["appointment_id"]}
    ))

    execute_transaction(ops)
    return prescription_id


def get_prescription_by_id(prescription_id: str) -> dict:
    """
    Return full prescription with all medicine details.
    Returns dict with a nested 'medicines' list, or None if not found.
    """
    presc = execute_query_one(
        """SELECT
               p.prescription_id,
               p.prescription_date,
               p.patient_id,
               pat.name        AS patient_name,
               p.doctor_id,
               d.name          AS doctor_name,
               d.specialization,
               p.appointment_id
           FROM PRESCRIPTION p
           JOIN PATIENT pat ON p.patient_id = pat.patient_id
           JOIN DOCTOR  d   ON p.doctor_id  = d.doctor_id
           WHERE p.prescription_id = :pid""",
        {"pid": prescription_id}
    )
    if not presc:
        return None

    medicines = execute_query(
        """SELECT
               pd.medicine_id,
               m.medicine_name,
               pd.quantity,
               pd.dosage_form,
               pd.dosage,
               pd.frequency,
               pd.duration_days,
               m.unit_price,
               m.stock_qty
           FROM PRESCRIPTION_DETAIL pd
           JOIN MEDICINE m ON pd.medicine_id = m.medicine_id
           WHERE pd.prescription_id = :pid
           ORDER BY pd.medicine_id ASC""",
        {"pid": prescription_id}
    )

    presc["medicines"] = medicines
    return presc


def get_pending_prescriptions() -> list:
    """
    Return prescriptions that have NOT yet been billed.
    Used by pharmacist dashboard to show pending work.
    """
    return execute_query(
        """SELECT
               p.prescription_id,
               p.prescription_date,
               p.patient_id,
               pat.name        AS patient_name,
               p.doctor_id,
               d.name          AS doctor_name,
               p.appointment_id
           FROM PRESCRIPTION p
           JOIN PATIENT pat ON p.patient_id = pat.patient_id
           JOIN DOCTOR  d   ON p.doctor_id  = d.doctor_id
           LEFT JOIN BILL b ON p.appointment_id = b.appointment_id
           WHERE b.bill_id IS NULL
             AND TRUNC(p.prescription_date) = TRUNC(SYSDATE)
           ORDER BY p.prescription_id ASC"""
    )


def get_prescriptions_by_patient(patient_id: str) -> list:
    """Return all prescriptions for a patient, most recent first."""
    return execute_query(
        """SELECT
               p.prescription_id,
               p.prescription_date,
               d.name          AS doctor_name,
               d.specialization,
               p.appointment_id
           FROM PRESCRIPTION p
           JOIN DOCTOR d ON p.doctor_id = d.doctor_id
           WHERE p.patient_id = :pid
           ORDER BY p.prescription_id ASC""",
        {"pid": patient_id}
    )
