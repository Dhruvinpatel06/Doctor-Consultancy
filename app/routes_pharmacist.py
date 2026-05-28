from flask import Blueprint, request, jsonify, render_template_string
from core_logic import medicine_trie
from models.prescription import get_pending_prescriptions, get_prescription_by_id
from models.bill import generate_bill_and_fulfill, get_bill_by_id
from models.patient import get_case_info, get_patient_by_id
from models.medical_record import get_records_by_appointment

pharmacist_bp = Blueprint("pharmacist", __name__, url_prefix="/api/pharmacist")

def _error(status, msg):
    return jsonify(error=msg), status

@pharmacist_bp.get("/medicine/search")
def search_medicine():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify(matches=[])
    try:
        matches = medicine_trie.search(q, limit=10)
        return jsonify(matches=matches)
    except Exception as e:
        return jsonify(error=str(e)), 500

@pharmacist_bp.get("/pending")
def get_pending():
    try:
        pending = get_pending_prescriptions()
        return jsonify(pending=pending)
    except Exception as e:
        return _error(500, "Failed to load pending prescriptions")

@pharmacist_bp.get("/prescription/<presc_id>")
def get_prescription(presc_id):
    try:
        p = get_prescription_by_id(presc_id)
        if not p:
            return _error(404, "Prescription not found")
        
        # Add case info (New vs Old)
        case_info = get_case_info(p["patient_id"])
        p["case_status"] = case_info["status"]
        p["suggested_fee"] = case_info["fee"]

        # Add clinical diagnosis
        record = get_records_by_appointment(p["appointment_id"])
        if record:
            p["diagnosis"] = record["diagnosis"]
            p["treatment"] = record["treatment"]
        else:
            p["diagnosis"] = "N/A"
            p["treatment"] = "N/A"

        return jsonify(prescription=p)
    except Exception as e:
        return _error(500, "Failed to load prescription details")

@pharmacist_bp.get("/prescription/<presc_id>/html")
def get_prescription_html(presc_id):
    """Generate a professional printable HTML prescription."""
    try:
        p = get_prescription_by_id(presc_id)
        if not p: return "Prescription not found", 404
        
        pat = get_patient_by_id(p["patient_id"])
        case_info = get_case_info(p["patient_id"])
        record = get_records_by_appointment(p["appointment_id"])
        
        from datetime import datetime
        # Calculate age roughly
        dob = pat["dob"]
        age = "N/A"
        if isinstance(dob, str):
            try:
                birth_date = datetime.strptime(dob, '%Y-%m-%d')
                age = (datetime.now() - birth_date).days // 365
            except: pass

        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 40px auto; padding: 20px; border: 1px solid #eee; }
                .header { text-align: center; border-bottom: 2px solid #0056b3; padding-bottom: 10px; margin-bottom: 30px; }
                .hospital-name { font-size: 28px; font-weight: bold; color: #0056b3; }
                .section { margin-bottom: 25px; }
                .section-title { font-weight: bold; font-size: 18px; border-bottom: 1px solid #ddd; margin-bottom: 10px; color: #555; }
                .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
                .label { font-weight: 600; color: #777; }
                table { width: 100%; border-collapse: collapse; margin-top: 10px; }
                th, td { text-align: left; padding: 12px; border-bottom: 1px solid #eee; }
                th { background-color: #f8f9fa; }
                .footer { margin-top: 50px; text-align: right; font-style: italic; border-top: 1px solid #ddd; padding-top: 10px; }
                .fee-box { background: #f0f7ff; padding: 15px; border-radius: 5px; margin-top: 20px; border-left: 5px solid #0056b3; }
            </style>
        </head>
        <body>
            <div class="header">
                <div class="hospital-name">Doctor Consulting System</div>
                <div>Medical Prescription & Invoice Summary</div>
            </div>

            <div class="section">
                <div class="section-title">Patient Information</div>
                <div class="grid">
                    <div><span class="label">Name:</span> {{ pat.name }}</div>
                    <div><span class="label">Patient ID:</span> {{ pat.patient_id }}</div>
                    <div><span class="label">Age:</span> {{ age }} Years</div>
                    <div><span class="label">Gender:</span> {{ pat.gender }}</div>
                    <div><span class="label">Blood Group:</span> {{ pat.blood_group }}</div>
                    <div><span class="label">Date:</span> {{ p.prescription_date }}</div>
                </div>
            </div>

            <div class="section">
                <div class="section-title">Clinical Diagnosis</div>
                <div style="background: #fff9db; padding: 10px; border-radius: 4px;">
                    {{ record.diagnosis if record else 'N/A' }}
                </div>
            </div>

            <div class="section">
                <div class="section-title">Prescribed Medicines</div>
                <table>
                    <thead>
                        <tr>
                            <th>Medicine</th>
                            <th>Dosage</th>
                            <th>Frequency</th>
                            <th>Duration</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for med in p.medicines %}
                        <tr>
                            <td><strong>{{ med.medicine_name }}</strong></td>
                            <td>{{ med.dosage }} {{ med.dosage_form }}</td>
                            <td>{{ med.frequency }}</td>
                            <td>{{ med.duration_days }} Days</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>

            <div class="section">
                <div class="section-title">Billing Summary</div>
                <div class="fee-box">
                    <div class="grid">
                        <div><span class="label">Case Type:</span> {{ case_info.status }}</div>
                        <div style="text-align: right;"><span class="label">Consultation Fee:</span> ₹{{ "%.2f"|format(case_info.fee) }}</div>
                    </div>
                </div>
            </div>

            <div class="footer">
                Prescribed by: Dr. {{ p.doctor_name }} ({{ p.specialization }})
            </div>
        </body>
        </html>
        """
        return render_template_string(html_template, p=p, pat=pat, case_info=case_info, record=record, age=age)
    except Exception as e:
        return f"Error generating prescription: {str(e)}", 500

@pharmacist_bp.post("/bill")
def generate_bill():
    data = request.get_json(silent=True) or {}
    required = ["patient_id", "appointment_id", "total_amount", "medicines"]
    if not all(k in data for k in required):
        return _error(400, "Missing required fields")
        
    try:
        bill_id = generate_bill_and_fulfill(data)
        
        # Refresh the autocomplete Trie with new stock levels
        from flask import current_app
        try:
            medicine_trie.load_from_db()
            current_app.logger.info(f"Medicine trie refreshed after bill {bill_id}")
        except Exception as te:
            current_app.logger.error(f"Failed to refresh medicine trie: {str(te)}")
            
        return jsonify(message="Bill generated and stock updated", bill_id=bill_id)
    except Exception as e:
        from flask import current_app
        current_app.logger.error(f"Billing Error: {str(e)}")
        return _error(500, f"Failed to generate bill: {str(e)}")

@pharmacist_bp.get("/inventory")
def get_inventory():
    from database.connection import execute_query
    try:
        inventory = execute_query(
            """SELECT medicine_id, medicine_name, stock_qty, unit_price, expiry_date 
               FROM MEDICINE ORDER BY medicine_id ASC"""
        )
        for med in inventory:
            med["low_stock"] = med["stock_qty"] < 50
        return jsonify(inventory=inventory)
    except Exception as e:
        return _error(500, "Failed to load inventory")

@pharmacist_bp.get("/bill/<bill_id>/print")
def get_bill_print(bill_id):
    """Generate a professional printable HTML bill/invoice."""
    try:
        bill = get_bill_by_id(bill_id)
        if not bill:
            return "Bill not found", 404
            
        pat = get_patient_by_id(bill["patient_id"])
        
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 40px auto; padding: 20px; border: 1px solid #eee; }
                .header { text-align: center; border-bottom: 2px solid #0056b3; padding-bottom: 10px; margin-bottom: 30px; }
                .hospital-name { font-size: 28px; font-weight: bold; color: #0056b3; }
                .section { margin-bottom: 25px; }
                .section-title { font-weight: bold; font-size: 18px; border-bottom: 1px solid #ddd; margin-bottom: 10px; color: #555; }
                .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
                .label { font-weight: 600; color: #777; }
                .footer { margin-top: 50px; text-align: center; font-style: italic; border-top: 1px solid #ddd; padding-top: 10px; }
                .fee-box { background: #f0f7ff; padding: 15px; border-radius: 5px; margin-top: 20px; border-left: 5px solid #0056b3; }
                .total-amount { font-size: 24px; font-weight: bold; color: #0056b3; }
                @media print {
                    body { border: none; margin: 0; padding: 0; }
                }
            </style>
        </head>
        <body>
            <div class="header">
                <div class="hospital-name">Doctor Consulting System</div>
                <div>Official Medical Invoice / Bill</div>
            </div>

            <div class="section">
                <div class="section-title">Invoice Details</div>
                <div class="grid">
                    <div><span class="label">Bill No:</span> {{ bill.bill_id }}</div>
                    <div><span class="label">Date:</span> {{ bill.bill_date }}</div>
                    <div><span class="label">Patient Name:</span> {{ pat.name }}</div>
                    <div><span class="label">Patient ID:</span> {{ pat.patient_id }}</div>
                    <div><span class="label">Appointment ID:</span> {{ bill.appointment_id }}</div>
                </div>
            </div>

            <div class="section">
                <div class="section-title">Payment Summary</div>
                <div class="fee-box">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span class="label">Total Amount Paid:</span>
                        <span class="total-amount">₹{{ "%.2f"|format(bill.total_amount) }}</span>
                    </div>
                </div>
            </div>

            <div class="footer">
                Thank you for choosing Doctor Consulting System.<br>
                This is a computer-generated invoice and does not require a signature.
            </div>
            
            <script>
                window.onload = function() {
                    window.print();
                };
                window.onafterprint = function() {
                    window.close();
                };
            </script>
        </body>
        </html>
        """
        return render_template_string(html_template, bill=bill, pat=pat)
    except Exception as e:
        return f"Error generating bill: {str(e)}", 500

@pharmacist_bp.get("/dispensing-history")
def get_dispensing_history():
    from database.connection import execute_query
    try:
        history = execute_query(
            """SELECT
                   b.bill_id, b.bill_date, b.total_amount,
                   p.name AS patient_name, p.patient_id,
                   a.appointment_id
               FROM BILL b
               JOIN APPOINTMENT a ON b.appointment_id = a.appointment_id
               JOIN PATIENT p ON a.patient_id = p.patient_id
               ORDER BY b.bill_id ASC
               FETCH FIRST 50 ROWS ONLY"""
        )
        return jsonify(history=history)
    except Exception as e:
        return _error(500, "Failed to load dispensing history")
