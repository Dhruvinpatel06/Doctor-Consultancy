"""
models/patient.py
─────────────────
Data Access Layer for the PATIENT table.
All functions return dicts or lists of dicts — never raw tuples.
"""

from database.connection import execute_query, execute_query_one, execute_transaction


def register_patient(data: dict) -> str:
    """
    Insert a new patient. Generates patient_id using seq_patient_id.

    Args:
        data: {name, dob, gender, blood_group, phone, address}
              dob must be a string 'YYYY-MM-DD' or a date object.

    Returns:
        The new patient_id string e.g. 'PAT007'.
    """
    seq_row = execute_query_one("SELECT seq_patient_id.NEXTVAL AS nxt FROM DUAL")
    patient_id = "PAT" + str(seq_row["nxt"]).zfill(3)

    execute_transaction([
        (
            """INSERT INTO PATIENT
               (patient_id, name, dob, gender, blood_group, phone, address, registration_date, login_password)
               VALUES (:pid, :name, TO_DATE(:dob,'YYYY-MM-DD'), :gender,
                       :blood_group, :phone, :address, SYSDATE, :password)""",
            {
                "pid":        patient_id,
                "name":       data["name"],
                "dob":        data["dob"],
                "gender":     data["gender"],
                "blood_group": data["blood_group"],
                "phone":      data["phone"],
                "address":    data["address"],
                "password":   data["password"]
            }
        )
    ])
    return patient_id


def get_patient_by_id(patient_id: str) -> dict:
    """
    Fetch a single patient by PK.
    Returns dict or None if not found.
    """
    return execute_query_one(
        """SELECT patient_id, name, dob, gender, blood_group,
                  phone, address, registration_date
           FROM PATIENT
           WHERE patient_id = :pid""",
        {"pid": patient_id}
    )


def search_patient(query: str) -> list:
    """
    Search patients by name (partial, case-insensitive) or exact patient_id.
    Returns list of dicts.
    """
    return execute_query(
        """SELECT patient_id, name, gender, blood_group, phone, registration_date
           FROM PATIENT
           WHERE UPPER(name) LIKE UPPER(:q)
              OR patient_id  = :exact
           ORDER BY patient_id ASC""",
        {"q": "%" + query + "%", "exact": query}
    )

def get_all_patients() -> list:
    """Return all patients."""
    return execute_query(
        """SELECT patient_id, name, gender, blood_group, phone, registration_date
           FROM PATIENT
           ORDER BY patient_id ASC"""
    )


def get_patient_history(patient_id: str) -> list:
    """
    Return full medical history for a patient:
    medical records joined with appointment details.
    Ordered most-recent first.
    """
    return execute_query(
        """SELECT
               mr.record_id,
               mr.diagnosis,
               mr.treatment,
               mr.record_date,
               a.appointment_id,
               a.appointment_datetime,
               a.initial_complaint,
               a.initial_patient_type,
               a.vitals_spo2,
               a.vitals_bp,
               a.vitals_weight,
               d.name        AS doctor_name,
               d.specialization
           FROM MEDICAL_RECORD mr
           JOIN APPOINTMENT a ON mr.appointment_id = a.appointment_id
           JOIN DOCTOR      d ON a.doctor_id        = d.doctor_id
           WHERE mr.patient_id = :pid
           ORDER BY a.appointment_id ASC""",
        {"pid": patient_id}
    )


def get_case_info(patient_id: str) -> dict:
    """
    Determine if the patient is a 'New Case' or 'Old Case' based on visit history.
    - New Case: 0 previous billed visits (200 RS)
    - Old Case: 1 or more previous billed visits (100 RS)
    """
    row = execute_query_one(
        "SELECT COUNT(*) AS visit_count FROM BILL WHERE patient_id = :pid",
        {"pid": patient_id}
    )
    count = int(row["visit_count"]) if row else 0
    
    if count == 0:
        return {"status": "New Case", "fee": 200.00}
    else:
        return {"status": "Old Case (Follow-up)", "fee": 100.00}


def get_patient_appointments(patient_id: str) -> list:
    """
    Return all appointments for a patient with doctor name and status.
    Ordered most-recent first.
    """
    return execute_query(
        """SELECT
               a.appointment_id,
               a.appointment_datetime,
               a.status,
               a.priority_level,
               a.initial_patient_type,
               a.initial_complaint,
               a.booked_by,
               d.name           AS doctor_name,
               d.specialization AS doctor_specialization
           FROM APPOINTMENT a
           JOIN DOCTOR d ON a.doctor_id = d.doctor_id
           WHERE a.patient_id = :pid
           ORDER BY a.appointment_id ASC""",
        {"pid": patient_id}
    )

def delete_patient(patient_id: str):
    """
    Delete a patient and cascade delete all their associated records in the correct order.
    """
    execute_transaction([
        # 1. Delete Prescription Details tied to this patient's prescriptions
        (
            """DELETE FROM PRESCRIPTION_DETAIL
               WHERE prescription_id IN (
                   SELECT prescription_id FROM PRESCRIPTION WHERE patient_id = :pid
               )""",
            {"pid": patient_id}
        ),
        # 2. Delete Prescriptions
        (
            "DELETE FROM PRESCRIPTION WHERE patient_id = :pid",
            {"pid": patient_id}
        ),
        # 3. Delete Medical Records
        (
            "DELETE FROM MEDICAL_RECORD WHERE patient_id = :pid",
            {"pid": patient_id}
        ),
        # 4. Delete Bills
        (
            "DELETE FROM BILL WHERE patient_id = :pid",
            {"pid": patient_id}
        ),
        # 5. Delete Appointments
        (
            "DELETE FROM APPOINTMENT WHERE patient_id = :pid",
            {"pid": patient_id}
        ),
        # 6. Finally, delete the Patient
        (
            "DELETE FROM PATIENT WHERE patient_id = :pid",
            {"pid": patient_id}
        )
    ])
