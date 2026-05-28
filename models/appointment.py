"""
models/appointment.py
─────────────────────
Data Access Layer for the APPOINTMENT table.
Handles creation, queue retrieval, status transitions, and vitals updates.
"""

from database.connection import execute_query, execute_query_one, execute_transaction


def create_appointment(data: dict) -> str:
    """
    Insert a new appointment with simultaneous co-booking and dynamic priority assignment.
    If the slot is empty: assigned Critical (1).
    If the slot has 1 booking: assigned General (5) unless incoming is explicitly Critical (1).
    If the slot has 2 bookings: preempts a general patient if incoming is Critical; raises ValueError otherwise.
    """
    from database.connection import get_connection

    appt_datetime = data.get("appointment_datetime")
    
    # Normalise appt_datetime
    if appt_datetime:
        if "T" in appt_datetime:
            appt_datetime = appt_datetime.replace("T", " ")
        if len(appt_datetime) == 16:
            appt_datetime += ":00"
        datetime_expr = "TO_DATE(:appt_dt, 'YYYY-MM-DD HH24:MI:SS')"
        dt_param = {"appt_dt": appt_datetime}
    else:
        datetime_expr = "SYSDATE"
        dt_param = {}

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            priority = int(data.get("priority_level", 3))
            pat_type = data.get("initial_patient_type", "General")
            is_incoming_critical = (priority == 1 or pat_type == "Critical")
            displaced_id = None

            # Apply co-booking and priority-grading only for scheduled future slots (which have a datetime)
            if appt_datetime:
                # 1. Lock rows for this doctor at this slot to serialize concurrent requests
                lock_sql = """
                    SELECT appointment_id, priority_level, initial_patient_type
                    FROM APPOINTMENT
                    WHERE doctor_id = :doctor_id
                      AND appointment_datetime = TO_DATE(:appt_dt, 'YYYY-MM-DD HH24:MI:SS')
                      AND status NOT IN ('Cancelled', 'No-Show')
                    FOR UPDATE
                """
                cur.execute(lock_sql, {
                    "doctor_id": data["doctor_id"],
                    "appt_dt": appt_datetime
                })
                existing = cur.fetchall()
                booking_count = len(existing)

                if booking_count == 0:
                    if is_incoming_critical:
                        priority = 1
                        pat_type = "Critical"
                    else:
                        # First booking in the slot -> Critical (High-Priority) [dynamic assignment fallback]
                        priority = 1
                        pat_type = "Critical"
                elif booking_count == 1:
                    if is_incoming_critical:
                        priority = 1
                        pat_type = "Critical"
                    else:
                        # Second booking in the slot -> General (Standard) [dynamic assignment fallback]
                        priority = 5
                        pat_type = "General"
                else:
                    # Already 2 bookings in the slot. If incoming is Critical, we try to preempt
                    if is_incoming_critical:
                        # Find if there is any general patient (priority_level >= 3) to displace
                        displaceable = sorted(
                            [{"appointment_id": r[0], "priority_level": r[1]} for r in existing if r[1] >= 3],
                            key=lambda x: -x["priority_level"]
                        )
                        if displaceable:
                            target_to_displace = displaceable[0]
                            displaced_id = target_to_displace["appointment_id"]
                            
                            # Cancel displaced appointment in DB
                            cancel_sql = """
                                UPDATE APPOINTMENT 
                                SET status = 'Cancelled' 
                                WHERE appointment_id = :daid
                            """
                            cur.execute(cancel_sql, {"daid": displaced_id})
                            
                            # Remove displaced appointment from active priority queue
                            from core_logic import priority_queue
                            priority_queue.remove(displaced_id)
                            
                            # Decrement doctor workload load balancer count
                            from core_logic import load_balancer
                            load_balancer.decrement_load(data["doctor_id"])
                            
                            priority = 1
                            pat_type = "Critical"
                        else:
                            raise ValueError("This 30-minute time slot is already fully booked by high-priority patients.")
                    else:
                        raise ValueError("This 30-minute time slot is already fully booked by two patients.")

            # 2. Get next sequence value
            cur.execute("SELECT seq_appointment_id.NEXTVAL AS nxt FROM DUAL")
            seq_val = cur.fetchone()[0]
            appointment_id = "APP" + str(seq_val).zfill(3)

            # 3. Insert the appointment
            insert_sql = f"""
                INSERT INTO APPOINTMENT
                (appointment_id, appointment_datetime, status, priority_level,
                 initial_patient_type, initial_complaint, booked_by,
                 patient_id, doctor_id, receptionist_id)
               VALUES
                (:aid, {datetime_expr}, :status, :priority,
                 :pat_type, :complaint, :booked_by,
                 :patient_id, :doctor_id, :receptionist_id)
            """
            
            params = {
                "aid":          appointment_id,
                "status":       data.get("status", "Queued" if not appt_datetime else "Pending"),
                "priority":     priority,
                "pat_type":     pat_type,
                "complaint":    data.get("initial_complaint", ""),
                "booked_by":    data["booked_by"],
                "patient_id":   data["patient_id"],
                "doctor_id":    data["doctor_id"],
                "receptionist_id": data.get("receptionist_id"),
                **dt_param
            }
            cur.execute(insert_sql, params)
            
            conn.commit()
            return appointment_id, displaced_id
            
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_queued_appointments(doctor_id: str = None) -> list:
    """
    Return all Queued appointments sorted by priority_level ASC
    (1=Critical first), then appointment_datetime ASC (FIFO within same priority).

    If doctor_id is provided, filters to that doctor only.
    Returns list of dicts enriched with patient and doctor names.
    """
    base_sql = """
        SELECT
            a.appointment_id,
            a.appointment_datetime,
            a.status,
            a.priority_level,
            a.initial_patient_type,
            a.initial_complaint,
            a.vitals_spo2,
            a.vitals_bp,
            a.vitals_weight,
            a.booked_by,
            a.patient_id,
            p.name          AS patient_name,
            p.blood_group,
            p.dob,
            a.doctor_id,
            d.name          AS doctor_name,
            d.specialization
        FROM APPOINTMENT a
        JOIN PATIENT p ON a.patient_id = p.patient_id
        JOIN DOCTOR  d ON a.doctor_id  = d.doctor_id
        WHERE a.status = 'Queued'
    """
    if doctor_id:
        base_sql += " AND a.doctor_id = :did"
        base_sql += " ORDER BY a.priority_level ASC, a.appointment_id ASC"
        return execute_query(base_sql, {"did": doctor_id})

    base_sql += " ORDER BY a.priority_level ASC, a.appointment_id ASC"
    return execute_query(base_sql)


def get_appointment_by_id(appointment_id: str) -> dict:
    """Fetch a single appointment with patient and doctor details."""
    return execute_query_one(
        """SELECT
               a.appointment_id,
               a.appointment_datetime,
               a.status,
               a.priority_level,
               a.initial_patient_type,
               a.initial_complaint,
               a.vitals_spo2,
               a.vitals_bp,
               a.vitals_weight,
               a.booked_by,
               a.patient_id,
               p.name        AS patient_name,
               p.blood_group,
               p.dob,
               p.phone       AS patient_phone,
               a.doctor_id,
               d.name        AS doctor_name,
               d.specialization
           FROM APPOINTMENT a
           JOIN PATIENT p ON a.patient_id = p.patient_id
           JOIN DOCTOR  d ON a.doctor_id  = d.doctor_id
           WHERE a.appointment_id = :aid""",
        {"aid": appointment_id}
    )


def update_appointment_status(appointment_id: str, status: str) -> bool:
    """
    Update appointment status.
    Valid values: 'Queued','In-Consultation','Completed','Cancelled','No-Show'
    Returns True on success.
    """
    execute_transaction([
        (
            "UPDATE APPOINTMENT SET status = :status WHERE appointment_id = :aid",
            {"status": status, "aid": appointment_id}
        )
    ])
    return True


def update_vitals_and_priority(appointment_id: str, vitals: dict, priority_level: int,
                                patient_type: str) -> bool:
    """
    Receptionist updates vitals and priority after triage.

    Args:
        vitals: {spo2, bp, weight}
        priority_level: 1-5
        patient_type: 'General' | 'Major' | 'Critical'
    """
    # Safe datatype conversion to prevent Oracle conversion errors on empty/non-numeric strings
    try:
        spo2_raw = vitals.get("spo2")
        spo2 = float(spo2_raw) if spo2_raw and str(spo2_raw).strip() != "" else None
    except (ValueError, TypeError):
        spo2 = None

    try:
        weight_raw = vitals.get("weight")
        weight = float(weight_raw) if weight_raw and str(weight_raw).strip() != "" else None
    except (ValueError, TypeError):
        weight = None

    bp = str(vitals.get("bp")).strip() if vitals.get("bp") and str(vitals.get("bp")).strip() != "" else None

    execute_transaction([
        (
            """UPDATE APPOINTMENT
               SET vitals_spo2          = :spo2,
                   vitals_bp            = :bp,
                   vitals_weight        = :weight,
                   priority_level       = :priority,
                   initial_patient_type = :pat_type
               WHERE appointment_id = :aid""",
            {
                "spo2":     spo2,
                "bp":       bp,
                "weight":   weight,
                "priority": priority_level,
                "pat_type": patient_type,
                "aid":      appointment_id,
            }
        )
    ])
    return True


def get_appointments_by_doctor_date(doctor_id: str, date_str: str) -> list:
    """
    Return all appointments for a doctor on a given date.
    Used by the time slot allocator to find booked slots.
    date_str format: 'YYYY-MM-DD'
    """
    return execute_query(
        """SELECT appointment_id, appointment_datetime, status, priority_level
           FROM APPOINTMENT
           WHERE doctor_id = :did
             AND TRUNC(appointment_datetime) = TO_DATE(:dt, 'YYYY-MM-DD')
             AND status NOT IN ('Cancelled', 'No-Show')
           ORDER BY appointment_datetime ASC""",
        {"did": doctor_id, "dt": date_str}
    )


def get_pending_requests() -> list:
    """Return all Pending (online, unreviewed) appointments for receptionist approval."""
    return execute_query(
        """SELECT
               a.appointment_id,
               a.appointment_datetime,
               a.status,
               a.priority_level,
               a.initial_patient_type,
               a.initial_complaint,
               a.patient_id,
               p.name          AS patient_name,
               p.phone         AS patient_phone,
               a.doctor_id,
               d.name          AS doctor_name,
               d.specialization
           FROM APPOINTMENT a
           JOIN PATIENT p ON a.patient_id = p.patient_id
           JOIN DOCTOR  d ON a.doctor_id  = d.doctor_id
           WHERE a.status = 'Pending'
             AND TRUNC(a.appointment_datetime) = TRUNC(SYSDATE)
           ORDER BY a.priority_level ASC, a.appointment_id ASC"""
    )


def approve_appointment(appointment_id: str, receptionist_id: str) -> bool:
    """Approve a Pending appointment: set status=Queued and link receptionist."""
    execute_transaction([(
        """UPDATE APPOINTMENT
               SET status = 'Queued',
                   receptionist_id = :rid
               WHERE appointment_id = :aid AND status = 'Pending'""",
        {"rid": receptionist_id, "aid": appointment_id}
    )])
    return True
