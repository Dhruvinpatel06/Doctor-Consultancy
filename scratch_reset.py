from database.connection import execute_transaction
execute_transaction([("UPDATE APPOINTMENT SET status = 'Queued' WHERE appointment_id = 'APP003'", {})])
print("Successfully reset APP003 to Queued.")
