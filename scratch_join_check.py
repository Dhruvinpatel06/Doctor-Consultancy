from database.connection import execute_query
res = execute_query("SELECT doctor_id, name, specialization FROM DOCTOR")
print("Doctors in DB:")
for r in res:
    print(r)
