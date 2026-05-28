from flask import Blueprint, request, jsonify, session
from models.doctor import get_all_doctors
from models.appointment import get_appointment_by_id, update_appointment_status
from models.prescription import create_full_prescription
from models.patient import get_patient_history
from core_logic import priority_queue, load_balancer, history_cache

doctor_bp = Blueprint("doctor", __name__, url_prefix="/api/doctor")

def _error(status_code, message):
    return jsonify(error=message), status_code

@doctor_bp.get("/list")
def list_doctors():
    try:
        return jsonify(doctors=get_all_doctors())
    except Exception:
        return _error(500, "Failed to load doctors")

@doctor_bp.get("/queue/<doctor_id>")
def get_queue(doctor_id):
    try:
        items = priority_queue.get_all_sorted(doctor_id=doctor_id)
        enriched = []
        for item in items:
            appt = get_appointment_by_id(item["appointment_id"])
            if appt:
                enriched.append(appt)
        return jsonify(queue=enriched)
    except Exception:
        return _error(500, "Failed to load doctor queue")

@doctor_bp.post("/call-next")
def call_next():
    data = request.get_json(silent=True) or {}
    doctor_id = data.get("doctor_id")
    if not doctor_id:
        return _error(400, "Missing doctor_id")
    
    try:
        next_appt = priority_queue.pop_highest(doctor_id=doctor_id)
        if not next_appt:
            return jsonify(message="Queue is empty", appointment=None)
            
        aid = next_appt["appointment_id"]
        update_appointment_status(aid, "In-Consultation")
        
        appt_details = get_appointment_by_id(aid)
        return jsonify(message="Patient called", appointment=appt_details)
    except Exception as e:
        return _error(500, f"Failed to call next patient: {str(e)}")

@doctor_bp.post("/override/<appointment_id>")
def override_patient(appointment_id):
    data = request.get_json(silent=True) or {}
    doctor_id = data.get("doctor_id")
    try:
        success = priority_queue.override(appointment_id, doctor_id)
        if not success:
            return _error(404, "Appointment not found in active queue")
        return jsonify(message="Override successful")
    except Exception:
        return _error(500, "Failed to override priority")

@doctor_bp.post("/consult-patient/<appointment_id>")
def consult_patient(appointment_id):
    data = request.get_json(silent=True) or {}
    doctor_id = data.get("doctor_id")
    if not doctor_id:
        return _error(400, "Missing doctor_id")
    try:
        appt_details = get_appointment_by_id(appointment_id)
        if not appt_details:
            return _error(404, "Appointment not found")
        priority_queue.remove(appointment_id)
        update_appointment_status(appointment_id, "In-Consultation")
        appt_details = get_appointment_by_id(appointment_id)
        return jsonify(message="Consultation started", appointment=appt_details)
    except Exception as e:
        return _error(500, f"Failed to start consultation: {str(e)}")

@doctor_bp.post("/consult")
def consult():
    data = request.get_json(silent=True) or {}
    required = ["patient_id", "doctor_id", "appointment_id", "diagnosis", "treatment", "medicines"]
    if not all(k in data for k in required):
        return _error(400, "Missing required fields")
        
    try:
        presc_id = create_full_prescription(data)
        load_balancer.decrement_load(data["doctor_id"])
        
        # invalidate cache for this patient
        history_cache.put(data["patient_id"], None)
        return jsonify(message="Consultation completed", prescription_id=presc_id)
    except Exception as e:
        return _error(500, f"Failed to complete consultation: {str(e)}")

@doctor_bp.get("/patient/<patient_id>/records")
def get_patient_records(patient_id):
    cached = history_cache.get(patient_id)
    if cached:
        return jsonify(records=cached)
        
    try:
        records = get_patient_history(patient_id)
        history_cache.put(patient_id, records)
        return jsonify(records=records)
    except Exception:
        return _error(500, "Failed to fetch medical records")
