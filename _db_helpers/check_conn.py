import sys
import oracledb

DB_USER = sys.argv[1]
DB_PASS = sys.argv[2]
DB_DSN  = sys.argv[3]

try:
    conn = oracledb.connect(user=DB_USER, password=DB_PASS, dsn=DB_DSN)
    cur  = conn.cursor()
    cur.execute("SELECT 1 FROM DUAL")
    conn.close()
    print("   [PASS] oracledb connection successful (" + DB_USER + "@" + DB_DSN + ")")
except Exception as e:
    print("   [FAIL] oracledb connection failed: " + str(e))
    sys.exit(1)
