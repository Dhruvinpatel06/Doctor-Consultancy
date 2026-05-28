import sys
import oracledb

DB_USER = sys.argv[1]
DB_PASS = sys.argv[2]
DB_DSN  = sys.argv[3]

try:
    conn = oracledb.connect(user=DB_USER, password=DB_PASS, dsn=DB_DSN)
    conn.close()
    print("         Connection successful.")
except Exception as e:
    print("   [ERROR] " + str(e))
    sys.exit(1)
