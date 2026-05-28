import sys
import oracledb

DB_USER = sys.argv[1]
DB_PASS = sys.argv[2]
DB_DSN  = sys.argv[3]

TABLES = [
    'DEPARTMENT','DOCTOR','RECEPTIONIST','PHARMACIST','PATIENT',
    'APPOINTMENT','MEDICINE','PRESCRIPTION','MEDICAL_RECORD',
    'BILL','PRESCRIPTION_DETAIL'
]

try:
    conn = oracledb.connect(user=DB_USER, password=DB_PASS, dsn=DB_DSN)
    cur  = conn.cursor()
    placeholders = ",".join(["'" + t + "'" for t in TABLES])
    cur.execute("SELECT COUNT(*) FROM user_tables WHERE table_name IN (" + placeholders + ")")
    count = cur.fetchone()[0]
    conn.close()
    if count == 11:
        print("          All 11 tables created successfully.")
    else:
        print("   [ERROR] Only " + str(count) + "/11 tables found.")
        sys.exit(1)
except Exception as e:
    print("   [ERROR] " + str(e))
    sys.exit(1)
