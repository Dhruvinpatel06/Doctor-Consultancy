"""
models/doctor.py
────────────────
Data Access Layer for DOCTOR and DEPARTMENT tables.
"""

from database.connection import execute_query, execute_query_one


def get_all_doctors() -> list:
    """
    Return all doctors with their department name.
    """
    return execute_query(
        """SELECT
               d.doctor_id,
               d.name,
               d.specialization,
               d.phone,
               d.license_no,
               d.dept_id,
               dp.dept_name,
               dp.location
           FROM DOCTOR d
           JOIN DEPARTMENT dp ON d.dept_id = dp.dept_id
           ORDER BY d.doctor_id ASC"""
    )


def get_doctor_by_id(doctor_id: str) -> dict:
    """
    Fetch a single doctor by PK with department info.
    Returns dict or None.
    """
    return execute_query_one(
        """SELECT
               d.doctor_id,
               d.name,
               d.specialization,
               d.phone,
               d.license_no,
               d.dept_id,
               dp.dept_name,
               dp.location
           FROM DOCTOR d
           JOIN DEPARTMENT dp ON d.dept_id = dp.dept_id
           WHERE d.doctor_id = :did""",
        {"did": doctor_id}
    )


def get_doctor_workload(doctor_id: str) -> int:
    """
    Return count of currently Queued or In-Consultation appointments
    for a doctor — used by the load balancer.
    """
    row = execute_query_one(
        """SELECT COUNT(*) AS cnt
           FROM APPOINTMENT
           WHERE doctor_id = :did
             AND status IN ('Queued', 'In-Consultation')""",
        {"did": doctor_id}
    )
    return int(row["cnt"]) if row else 0


def get_all_workloads() -> list:
    """
    Return workload count for every doctor in one query.
    Used to initialise the load balancer min-heap at startup.
    Returns list of {doctor_id, name, specialization, workload}.
    """
    return execute_query(
        """SELECT
               d.doctor_id,
               d.name,
               d.specialization,
               COUNT(a.appointment_id) AS workload
           FROM DOCTOR d
           LEFT JOIN APPOINTMENT a
               ON d.doctor_id = a.doctor_id
              AND a.status IN ('Queued', 'In-Consultation')
              AND TRUNC(a.appointment_datetime) = TRUNC(SYSDATE)
           GROUP BY d.doctor_id, d.name, d.specialization
           ORDER BY workload ASC, d.doctor_id ASC"""
    )


def get_all_departments() -> list:
    """Return all departments."""
    return execute_query(
        "SELECT dept_id, dept_name, location FROM DEPARTMENT ORDER BY dept_id ASC"
    )
