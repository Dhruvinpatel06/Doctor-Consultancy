import sys
import oracledb

DB_USER = sys.argv[1]
DB_PASS = sys.argv[2]
DB_DSN  = sys.argv[3]

try:
    conn = oracledb.connect(user=DB_USER, password=DB_PASS, dsn=DB_DSN)
    cur  = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM APPOINTMENT WHERE status = 'Queued'")
    queued = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM MEDICINE")
    meds = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM user_sequences WHERE sequence_name LIKE 'SEQ_%'")
    seqs = cur.fetchone()[0]

    conn.close()

    print("          Queued appointments : " + str(queued) + "  (expected 2)")
    print("          Medicines in stock  : " + str(meds)   + "  (expected 8)")
    print("          Sequences created   : " + str(seqs)   + "  (expected 5)")

    if queued == 2 and meds == 8 and seqs == 5:
        sys.exit(0)
    else:
        sys.exit(1)
except Exception as e:
    print("   [ERROR] " + str(e))
    sys.exit(1)
