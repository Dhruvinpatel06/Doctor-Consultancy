from database.connection import execute_query
rows = execute_query("SELECT appointment_id, status, doctor_id, appointment_datetime FROM APPOINTMENT")
for r in rows:
    print(r)
