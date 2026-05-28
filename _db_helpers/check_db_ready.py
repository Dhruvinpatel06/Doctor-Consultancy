import sys
import oracledb

DB_USER = sys.argv[1]
DB_PASS = sys.argv[2]
DB_DSN  = sys.argv[3]

try:
    conn  = oracledb.connect(user=DB_USER, password=DB_PASS, dsn=DB_DSN)
    cur   = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM PATIENT")
    count = cur.fetchone()[0]
    conn.close()
    print("          OK -- Connected. PATIENT table has " + str(count) + " rows.")
except Exception as e:
    print("   [ERROR] DB connection failed: " + str(e))
    print("          Run setup_db.bat to initialise the database.")
    sys.exit(1)
