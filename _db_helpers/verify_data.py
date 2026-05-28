import sys
import oracledb

DB_USER = sys.argv[1]
DB_PASS = sys.argv[2]
DB_DSN  = sys.argv[3]

EXPECTED = {
    'DEPARTMENT': 3, 'DOCTOR': 4,
    'RECEPTIONIST': 1, 'PHARMACIST': 1,
    'PATIENT': 6, 'APPOINTMENT': 8,
    'MEDICINE': 8,   'PRESCRIPTION': 5, 'MEDICAL_RECORD': 5,
    'BILL': 5,       'PRESCRIPTION_DETAIL': 8
}

try:
    conn = oracledb.connect(user=DB_USER, password=DB_PASS, dsn=DB_DSN)
    cur  = conn.cursor()
    all_ok = True
    for tbl, exp in EXPECTED.items():
        cur.execute("SELECT COUNT(*) FROM " + tbl)
        actual = cur.fetchone()[0]
        status = "OK  " if actual == exp else "FAIL"
        if actual != exp:
            all_ok = False
        print("          " + status + "  " + tbl.ljust(22) + str(actual) + "/" + str(exp))
    conn.close()
    sys.exit(0 if all_ok else 1)
except Exception as e:
    print("   [ERROR] " + str(e))
    sys.exit(1)
