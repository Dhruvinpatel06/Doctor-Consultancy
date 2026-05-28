import sys
import os

project_dir = sys.argv[4].strip().strip('"').rstrip('\\').rstrip('/')
os.chdir(project_dir)
sys.path.insert(0, project_dir)

from database.connection import execute_query

# Tables whose row count is fixed (seed data only, never modified by app)
EXACT_EXPECTED = {
    'DEPARTMENT': 3, 'DOCTOR': 4,
    'RECEPTIONIST': 1, 'PHARMACIST': 1,
    'MEDICINE': 8,
}

# Tables that grow dynamically during app usage (accept >= seed count)
MIN_EXPECTED = {
    'PATIENT': 6, 'APPOINTMENT': 8,
    'PRESCRIPTION': 5, 'MEDICAL_RECORD': 5,
    'BILL': 5, 'PRESCRIPTION_DETAIL': 8
}

all_ok = True

for table, exp in EXACT_EXPECTED.items():
    try:
        rows   = execute_query("SELECT COUNT(*) AS cnt FROM " + table)
        actual = rows[0]['cnt']
        status = 'PASS' if actual == exp else 'FAIL'
        if actual != exp:
            all_ok = False
        print("   [" + status + "] " + table.ljust(22) + " rows=" + str(actual) + "  (expected " + str(exp) + ")")
    except Exception as e:
        print("   [FAIL] " + table + " -- " + str(e))
        all_ok = False

for table, exp in MIN_EXPECTED.items():
    try:
        rows   = execute_query("SELECT COUNT(*) AS cnt FROM " + table)
        actual = rows[0]['cnt']
        status = 'PASS' if actual >= exp else 'FAIL'
        if actual < exp:
            all_ok = False
        print("   [" + status + "] " + table.ljust(22) + " rows=" + str(actual) + "  (expected >= " + str(exp) + ")")
    except Exception as e:
        print("   [FAIL] " + table + " -- " + str(e))
        all_ok = False

sys.exit(0 if all_ok else 1)
