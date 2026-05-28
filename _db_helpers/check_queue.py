import sys
import os

project_dir = sys.argv[1].strip().strip('"').rstrip('\\').rstrip('/')
os.chdir(project_dir)
sys.path.insert(0, project_dir)

from database.connection import execute_query

try:
    rows = execute_query(
        "SELECT a.appointment_id, p.name AS patient_name, "
        "a.priority_level, a.initial_patient_type "
        "FROM APPOINTMENT a JOIN PATIENT p ON a.patient_id = p.patient_id "
        "WHERE a.status = :s ORDER BY a.priority_level",
        {'s': 'Queued'}
    )
    if not rows:
        print("   [WARN] No queued appointments found.")
    else:
        for r in rows:
            print("   [INFO] " + r['appointment_id'] +
                  "  patient=" + r['patient_name'].ljust(15) +
                  "  priority=" + str(r['priority_level']) +
                  "  type=" + r['initial_patient_type'])
        print("   [PASS] " + str(len(rows)) + " queued appointment(s) found.")
except Exception as e:
    print("   [FAIL] Queue check failed: " + str(e))
    sys.exit(1)
