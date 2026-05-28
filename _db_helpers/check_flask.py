import sys
import os

project_dir = sys.argv[1].strip().strip('"').rstrip('\\').rstrip('/')
os.chdir(project_dir)
sys.path.insert(0, project_dir)

try:
    from app import create_app
    app   = create_app()
    rules = [str(r) for r in app.url_map.iter_rules()]
    all_ok = True
    for bp in ['patient', 'receptionist', 'doctor', 'pharmacist']:
        found  = any(bp in r for r in rules)
        status = 'PASS' if found else 'FAIL'
        if not found:
            all_ok = False
        print("   [" + status + "] Blueprint registered: " + bp)
    print("   [PASS] Flask app created successfully.")
    sys.exit(0 if all_ok else 1)
except Exception as e:
    print("   [FAIL] Flask app creation failed: " + str(e))
    sys.exit(1)
