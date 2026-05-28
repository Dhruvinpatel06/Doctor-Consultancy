"""
app/__init__.py
───────────────
Flask application factory.

Usage:
    from app import create_app
    app = create_app()
"""

from flask import Flask, jsonify, render_template, request, session, redirect
import oracledb
import os
import logging
from logging.handlers import TimedRotatingFileHandler

import config


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.secret_key = config.SECRET_KEY

    # ── Configure Logging (Date-wise) ─────────────────────────────────────────
    from datetime import datetime
    os.makedirs("logs", exist_ok=True)
    current_date = datetime.now().strftime("%Y-%m-%d")
    log_filename = f"logs/{current_date}_clinic.log"
    log_handler = TimedRotatingFileHandler(log_filename, when="midnight", interval=1, backupCount=30)
    log_handler.suffix = "%Y-%m-%d"
    log_formatter = logging.Formatter('%(asctime)s - %(levelname)s - [%(remote_addr)s] - %(message)s')
    log_handler.setFormatter(log_formatter)
    
    # Custom log record to inject remote_addr safely
    old_factory = logging.getLogRecordFactory()
    def record_factory(*args, **kwargs):
        record = old_factory(*args, **kwargs)
        record.remote_addr = request.remote_addr if request else "system"
        return record
    logging.setLogRecordFactory(record_factory)

    app.logger.addHandler(log_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info("Application started successfully.")

    @app.after_request
    def log_response(response):
        if not request.path.startswith("/static/"):
            app.logger.info(f"{request.method} {request.path} - Status: {response.status_code}")
        return response

    # ── Initialize DS singletons from DB ─────────────────────────────────────
    from core_logic import priority_queue, medicine_trie, load_balancer
    priority_queue.load_from_db()    # loads all Queued appointments into Max-Heap
    medicine_trie.load_from_db()     # loads all medicines into Trie
    load_balancer.initialize()       # loads doctor workloads into Min-Heap
    # slot_allocator and history_cache need no startup loading

    # ── Register blueprints ───────────────────────────────────────────────────
    from app.routes_patient      import patient_bp
    from app.routes_receptionist import receptionist_bp
    from app.routes_doctor       import doctor_bp
    from app.routes_pharmacist   import pharmacist_bp


    app.register_blueprint(patient_bp)
    app.register_blueprint(receptionist_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(pharmacist_bp)


    # ── Security & Access Control ─────────────────────────────────────────────
    @app.before_request
    def check_auth():
        path = request.path
        
        # 1. Public paths allowed without session
        public_paths = ["/", "/api/login", "/api/logout", "/api/health", "/api/register-patient"]
        if path in public_paths or path.startswith("/static/") or path == "/favicon.ico":
            return None

        # 2. Check session presence
        user_id = session.get("user_id")
        role = session.get("role")
        
        if not user_id or not role:
            if path.startswith("/api/"):
                return jsonify(error="Unauthorized. Please log in."), 401
            return redirect("/")
            
        role_lower = role.lower()
        parts = path.strip("/").split("/")
        
        # 4. UI Routes Validation: Unique Private Dashboards (e.g. /patient/PAT001)
        ui_roles = ["patient", "receptionist", "doctor", "pharmacist"]
        if parts[0].lower() in ui_roles:
            # Prevent accessing another role's dashboard
            if role_lower != parts[0].lower():
                return redirect(f"/{role_lower}/{user_id}")
            # Prevent accessing another user's private dashboard ID
            if len(parts) > 1 and parts[1] != user_id:
                return redirect(f"/{role_lower}/{user_id}")
                
        # 5. API Routes Validation: Data Isolation
        if len(parts) >= 2 and parts[0] == "api" and parts[1].lower() in ui_roles:
            target_api_role = parts[1].lower()
            
            # Special case: allow any authenticated user to see the doctor list
            if target_api_role == "patient" and len(parts) >= 3 and parts[2] == "doctors":
                return None

            # Special case: allow doctors to search medicine via pharmacist endpoint
            if target_api_role == "pharmacist" and len(parts) >= 4 and parts[2] == "medicine" and parts[3] == "search" and role_lower in ["doctor", "pharmacist"]:
                return None

            if role_lower == target_api_role:
                # Protect Patient Data: Patients can only access their own profile and history
                if role_lower == "patient" and len(parts) >= 3:
                    requested_id = parts[2]
                    # Generic patient endpoints that do not carry a patient_id in parts[2]
                    _open_patient_routes = {"doctors", "book-appointment", "slots"}
                    if requested_id not in _open_patient_routes and requested_id != user_id:
                        app.logger.warning(f"Data isolation violation: {user_id} ({role_lower}) tried to access {path}")
                        return jsonify(error="Forbidden: Data isolation policy violated"), 403
            else:
                # Cross-role API logic: Receptionist/Doctor/Pharmacist need access to specific patient data
                _cross_role_allowed = (target_api_role == "patient" and role_lower in ["receptionist", "doctor", "pharmacist"])
                if not _cross_role_allowed:
                    app.logger.warning(f"Forbidden API access: {user_id} ({role_lower}) tried to access {path} (target: {target_api_role})")
                    return jsonify(error="Forbidden API access"), 403



    # ── Global error handlers ─────────────────────────────────────────────────
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify(error=str(e.description)), 400

    @app.errorhandler(404)
    def not_found(e):
        return jsonify(error="Resource not found"), 404

    @app.errorhandler(409)
    def conflict(e):
        return jsonify(error=str(e.description)), 409

    @app.errorhandler(500)
    def internal_error(e):
        # Never expose raw tracebacks to the client
        return jsonify(error="Internal server error. Please try again."), 500

    @app.errorhandler(oracledb.DatabaseError)
    def db_error(e):
        error_obj, = e.args
        app.logger.error(f"Database Error: {str(e)}")
        
        if not hasattr(error_obj, 'code'):
            return jsonify(error="Database error. Please try again."), 500

        # ORA-00001 = unique constraint violated (duplicate PK)
        if error_obj.code == 1:
            return jsonify(error="Duplicate entry — record already exists."), 409
        
        # ORA-02290 = check constraint violated (e.g. stock_qty >= 0)
        if error_obj.code == 2290:
            return jsonify(error="Operation failed: Data validation or insufficient stock."), 400
            
        return jsonify(error="Database error. Please try again."), 500

    @app.get("/api/health")
    def health():
        """
        Verifies Flask is running and the DB connection pool is reachable.
        Returns 200 on success, 500 if DB is unreachable.
        """
        try:
            from database.connection import execute_query
            row = execute_query("SELECT 1 AS ok FROM DUAL")
            db_ok = len(row) == 1 and row[0].get("ok") == 1
        except Exception as exc:
            return jsonify(status="error", db=str(exc)), 500
        return jsonify(
            status="ok", 
            db="connected" if db_ok else "unreachable",
            blueprints=["patient", "receptionist", "doctor", "pharmacist"],
            session={
                "logged_in": "user_id" in session,
                "role": session.get("role"),
                "user_id": session.get("user_id")
            }
        ), 200

    # ── UI Routes ─────────────────────────────────────────────────────────────
    @app.route("/")
    def index():
        if "user_id" in session and "role" in session:
            return redirect(f"/{session['role']}/{session['user_id']}")
        return render_template("index.html")

    @app.route("/patient/<user_id>")
    def patient_dashboard(user_id):
        return render_template("patient_dashboard.html")

    @app.route("/receptionist/<user_id>")
    def receptionist_dashboard(user_id):
        return render_template("receptionist_dashboard.html")

    @app.route("/doctor/<user_id>")
    def doctor_dashboard(user_id):
        return render_template("doctor_dashboard.html")

    @app.route("/pharmacist/<user_id>")
    def pharmacist_dashboard(user_id):
        return render_template("pharmacist_dashboard.html")



    # ── Authentication Route ──────────────────────────────────────────────────
    @app.post("/api/login")
    def login():
        data = request.get_json(silent=True) or {}
        role = data.get("role")
        name = data.get("name", "").strip()
        password = data.get("password", "")

        if not all([role, name, password]):
            app.logger.warning("Failed login attempt: Missing fields")
            return jsonify(error="All fields are required"), 400

        # Password logic
        if role != "patient":
            # For staff, password must be name + '123'
            if password != f"{name}123":
                app.logger.warning(f"Failed login attempt: Invalid password for user '{name}' ({role})")
                return jsonify(error="Invalid credentials"), 401

        table_map = {
            "patient": "PATIENT",
            "doctor": "DOCTOR",
            "receptionist": "RECEPTIONIST",
            "pharmacist": "PHARMACIST"
        }
        table = table_map.get(role)
        if not table:
            return jsonify(error="Invalid role"), 400

        try:
            from database.connection import execute_query
            if role == "patient":
                rows = execute_query(
                    f"SELECT * FROM {table} WHERE UPPER(name) = UPPER(:name) AND login_password = :password", 
                    {"name": name, "password": password}
                )
            else:
                rows = execute_query(
                    f"SELECT * FROM {table} WHERE UPPER(name) = UPPER(:name)", 
                    {"name": name}
                )

            if not rows:
                app.logger.warning(f"Failed login attempt: User '{name}' not found or invalid password ({role})")
                return jsonify(error="Invalid credentials"), 401

            user = rows[0]
            # Get the primary key column, e.g., patient_id
            user_id_col = f"{role}_id"
            user_id = user.get(user_id_col, "")

            session["user_id"] = user_id
            session["role"] = role

            app.logger.info(f"Successful login: User '{name}' as {role} ({user_id})")
            return jsonify(message="Login successful", user_id=user_id, redirect=f"/{role}/{user_id}"), 200
        except Exception as e:
            app.logger.error(f"Login database error: {str(e)}")
            return jsonify(error="Internal server error. Please try again."), 500

    @app.get("/logout")
    def logout_page():
        """GET /logout — clear server session and send user to the login page.
        Called by run.bat on every startup so stale browser sessions never
        auto-redirect into a dashboard."""
        user = session.get("user_id", "Unknown")
        app.logger.info(f"Session cleared on startup/logout: {user}")
        session.clear()
        return redirect("/")

    @app.post("/api/logout")
    def logout():
        user = session.get("user_id", "Unknown")
        app.logger.info(f"Logout: User {user}")
        session.clear()
        return jsonify(message="Logged out successfully"), 200

    # ── Patient Self-Registration ─────────────────────────────────────────────
    @app.post("/api/register-patient")
    def register_new_patient():
        """Public endpoint: allows a new patient to self-register from the login page.
        Creates the patient record and auto-logs them in."""
        data = request.get_json(silent=True) or {}
        required = ["name", "dob", "gender", "blood_group", "phone", "address", "password"]
        missing = [f for f in required if not data.get(f, "").strip()]
        if missing:
            return jsonify(error=f"Missing required fields: {', '.join(missing)}"), 400

        name = data["name"].strip()
        # Validate gender
        if data["gender"] not in ("Male", "Female", "Other"):
            return jsonify(error="Gender must be Male, Female, or Other"), 400
        # Validate blood group
        valid_bg = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
        if data["blood_group"] not in valid_bg:
            return jsonify(error=f"Blood group must be one of: {', '.join(valid_bg)}"), 400
        # Validate phone (digits only, 10-15 length)
        phone = data["phone"].strip()
        if not phone.isdigit() or len(phone) < 10 or len(phone) > 15:
            return jsonify(error="Phone must be 10-15 digits"), 400

        # Check if patient with same name + phone already exists
        try:
            from database.connection import execute_query
            existing = execute_query(
                "SELECT patient_id FROM PATIENT WHERE UPPER(name) = UPPER(:name) AND phone = :phone",
                {"name": name, "phone": phone}
            )
            if existing:
                return jsonify(error="A patient with this name and phone number already exists. Please log in instead."), 409
        except Exception as e:
            app.logger.error(f"Registration duplicate check failed: {str(e)}")
            return jsonify(error="Registration failed. Please try again."), 500

        try:
            from models.patient import register_patient
            patient_data = {
                "name":        name,
                "dob":         data["dob"].strip(),
                "gender":      data["gender"],
                "blood_group": data["blood_group"],
                "phone":       phone,
                "address":     data["address"].strip(),
                "password":    data["password"].strip(),
            }
            patient_id = register_patient(patient_data)

            # Auto-login the new patient
            session["user_id"] = patient_id
            session["role"] = "patient"

            app.logger.info(f"New patient registered and logged in: {name} ({patient_id})")
            return jsonify(
                message="Registration successful! Welcome aboard.",
                patient_id=patient_id,
                redirect=f"/patient/{patient_id}"
            ), 201
        except Exception as e:
            app.logger.error(f"Patient registration failed: {str(e)}")
            return jsonify(error="Registration failed. Please try again."), 500

    @app.get("/api/search")
    def global_search():
        if not session.get("user_id"):
            return jsonify(error="Unauthorized"), 401
            
        q = request.args.get("q", "").strip()
        if not q or len(q) < 2:
            return jsonify(patients=[], doctors=[], appointments=[])
            
        try:
            from database.connection import execute_query
            search_pattern = f"%{q.upper()}%"
            
            # 1. Patients Search
            patients = execute_query(
                """
                SELECT patient_id, name, phone 
                FROM PATIENT 
                WHERE patient_id = :exact 
                   OR UPPER(name) LIKE :q 
                   OR UPPER(phone) LIKE :q
                ORDER BY patient_id ASC
                """,
                {"q": search_pattern, "exact": q}
            )
            
            # 2. Doctors Search
            doctors = execute_query(
                """
                SELECT doctor_id, name, specialization 
                FROM DOCTOR 
                WHERE doctor_id = :exact 
                   OR UPPER(name) LIKE :q 
                   OR UPPER(specialization) LIKE :q
                ORDER BY doctor_id ASC
                """,
                {"q": search_pattern, "exact": q}
            )
            
            # 3. Appointments Search
            appointments = execute_query(
                """
                SELECT a.appointment_id, p.name AS patient_name, d.name AS doctor_name, a.status 
                FROM APPOINTMENT a
                JOIN PATIENT p ON a.patient_id = p.patient_id
                JOIN DOCTOR d ON a.doctor_id = d.doctor_id
                WHERE UPPER(a.appointment_id) LIKE :q 
                   OR UPPER(p.name) LIKE :q 
                   OR UPPER(d.name) LIKE :q 
                   OR UPPER(a.status) LIKE :q
                ORDER BY a.appointment_id ASC
                """,
                {"q": search_pattern}
            )
            
            return jsonify(
                patients=patients,
                doctors=doctors,
                appointments=appointments
            ), 200
            
        except Exception as e:
            app.logger.error(f"Global search database error: {str(e)}")
            return jsonify(error="Search query failed"), 500

    return app
