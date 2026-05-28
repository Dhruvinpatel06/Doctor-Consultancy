"""
models/bill.py
──────────────
Data Access Layer for the BILL table.
"""

from database.connection import execute_query, execute_query_one, execute_transaction


def generate_bill_and_fulfill(data: dict) -> str:
    """
    Insert a new bill and decrement medicine stock atomically.

    Args:
        data: {
            patient_id,
            appointment_id,
            total_amount,      # float: consultation fee + medicine costs
            medicines: [
                {"medicine_id": str, "quantity": int}, ...
            ]
        }

    Returns:
        bill_id string e.g. 'BILL006'
    """
    seq_row = execute_query_one("SELECT seq_bill_id.NEXTVAL AS nxt FROM DUAL")
    bill_id = "BILL" + str(seq_row["nxt"]).zfill(3)

    ops = []
    
    # 1. Insert Bill
    ops.append((
        """INSERT INTO BILL
           (bill_id, total_amount, bill_date, patient_id, appointment_id)
           VALUES (:bid, :amount, SYSDATE, :patient_id, :appt_id)""",
        {
            "bid":        bill_id,
            "amount":     data["total_amount"],
            "patient_id": data["patient_id"],
            "appt_id":    data["appointment_id"],
        }
    ))
    
    # 2. Decrement Stock
    for med in data.get("medicines", []):
        ops.append((
            """UPDATE MEDICINE 
               SET stock_qty = stock_qty - :qty 
               WHERE medicine_id = :mid""",
            {"qty": med["quantity"], "mid": med["medicine_id"]}
        ))

    execute_transaction(ops)
    return bill_id


def get_bill_by_appointment(appointment_id: str) -> dict:
    """
    Return bill for a given appointment, with patient name.
    Returns dict or None.
    """
    return execute_query_one(
        """SELECT
               b.bill_id,
               b.total_amount,
               b.bill_date,
               b.patient_id,
               p.name      AS patient_name,
               b.appointment_id
           FROM BILL b
           JOIN PATIENT p ON b.patient_id = p.patient_id
           WHERE b.appointment_id = :aid""",
        {"aid": appointment_id}
    )


def get_bill_by_id(bill_id: str) -> dict:
    """Return a bill by its PK."""
    return execute_query_one(
        """SELECT
               b.bill_id,
               b.total_amount,
               b.bill_date,
               b.patient_id,
               p.name      AS patient_name,
               b.appointment_id
           FROM BILL b
           JOIN PATIENT p ON b.patient_id = p.patient_id
           WHERE b.bill_id = :bid""",
        {"bid": bill_id}
    )


def get_bills_by_patient(patient_id: str) -> list:
    """Return all bills for a patient, most recent first."""
    return execute_query(
        """SELECT
               b.bill_id,
               b.total_amount,
               b.bill_date,
               b.appointment_id
           FROM BILL b
           WHERE b.patient_id = :pid
           ORDER BY b.bill_date DESC""",
        {"pid": patient_id}
    )


def get_daily_revenue(date_str: str = None) -> dict:
    """
    Return total revenue for a given date (defaults to today).
    date_str format: 'YYYY-MM-DD'
    """
    if date_str:
        row = execute_query_one(
            """SELECT NVL(SUM(total_amount), 0) AS revenue, COUNT(*) AS bill_count
               FROM BILL
               WHERE TRUNC(bill_date) = TO_DATE(:dt, 'YYYY-MM-DD')""",
            {"dt": date_str}
        )
    else:
        row = execute_query_one(
            """SELECT NVL(SUM(total_amount), 0) AS revenue, COUNT(*) AS bill_count
               FROM BILL
               WHERE TRUNC(bill_date) = TRUNC(SYSDATE)"""
        )
    return row
