"""
app/routes_receptionist.py
──────────────────────────
Flask Blueprint: /api/receptionist
Phase 5B: Receptionist Module
"""

from flask import Blueprint, request, jsonify, session
from models.patient import search_patient, register_patient, get_all_patients, delete_patient
from models.appointment import (
    create_appointment, update_vitals_and_priority, get_appointment_by_id,
    get_pending_requests, approve_appointment, update_appointment_status
)
from models.doctor import get_all_doctors
from core_logic import priority_queue, load_balancer, slot_allocator
import oracledb

receptionist_bp = Blueprint("receptionist", __name__, url_prefix="/api/receptionist")

def _error(status_code, message):
    return jsonify(error=message), status_code

@receptionist_bp.get("/patients/search")
def search_patients():
    q = request.args.get("q", "").strip()
    try:
        if not q:
            matches = get_all_patients()
        else:
            matches = search_patient(q)
        return jsonify(matches=matches)
    except Exception as e:
        return _error(500, "Database error during search")

@receptionist_bp.delete("/patients/<patient_id>")
def delete_patient_route(patient_id):
    try:
        delete_patient(patient_id)
        return jsonify(message="Patient and all associated records deleted successfully")
    except Exception as e:
        return _error(500, f"Failed to delete patient: {str(e)}")

@receptionist_bp.post("/book-walkin")
def book_walkin():
    data = request.get_json(silent=True) or {}
    patient_id = data.get("patient_id")
    
    if not patient_id:
        if data.get("name") and data.get("phone"):
            try:
                patient_id = register_patient(data)
            except Exception:
                return _error(500, "Failed to register new patient")
        else:
            return _error(400, "Missing patient_id or required patient details (name, phone)")

    doctor_id = data.get("doctor_id")
    if not doctor_id:
        return _error(400, "Missing doctor_id")

    priority = int(data.get("priority_level", 3))
    pat_type = data.get("initial_patient_type", "General")

    appointment_data = {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "receptionist_id": session.get("user_id"),
        "booked_by": "Receptionist",
        "initial_complaint": data.get("initial_complaint", ""),
        "initial_patient_type": pat_type,
        "priority_level": priority,
    }

    try:
        aid, displaced_id = create_appointment(appointment_data)
        if aid:
            # Enqueue and update workload
            priority_queue.push(aid, priority, doctor_id)
            load_balancer.increment_load(doctor_id)
        return jsonify(appointment_id=aid, patient_id=patient_id, displaced_appointment_id=displaced_id), 201
    except Exception:
        return _error(500, "Failed to book appointment")

@receptionist_bp.post("/triage")
def triage():
    data = request.get_json(silent=True) or {}
    aid = data.get("appointment_id")
    vitals = data.get("vitals", {})
    priority = int(data.get("priority_level", 3))
    pat_type = data.get("patient_type", "General")
    
    if not aid:
        return _error(400, "Missing appointment_id")
    
    try:
        update_vitals_and_priority(aid, vitals, priority, pat_type)
        appt = get_appointment_by_id(aid)
        if appt:
            priority_queue.push(aid, priority, appt["doctor_id"])
        return jsonify(message="Triage updated successfully", appointment_id=aid)
    except Exception as e:
        from flask import current_app
        current_app.logger.error(f"Triage Error for {aid}: {str(e)}")
        return _error(500, "Failed to update triage information")

@receptionist_bp.get("/queue")
def get_queue():
    try:
        items = priority_queue.get_all_sorted()
        enriched = []
        for item in items:
            appt = get_appointment_by_id(item["appointment_id"])
            if appt:
                enriched.append(appt)
        return jsonify(queue=enriched)
    except Exception:
        return _error(500, "Failed to retrieve live queue")

@receptionist_bp.get("/doctors")
def get_doctors():
    try:
        docs = get_all_doctors()
        return jsonify(doctors=docs)
    except Exception:
        return _error(500, "Failed to fetch doctors")

@receptionist_bp.get("/auto-assign")
def auto_assign():
    return _error(400, "Automated doctor assignment is disabled in the project configuration. Please manually select a doctor.")


@receptionist_bp.get("/time-slots/<string:doctor_id>/<string:date_str>")
def get_time_slots(doctor_id, date_str):
    try:
        slots = slot_allocator.find_free_slots(doctor_id, date_str)
        return jsonify(slots=slots)
    except Exception:
        return _error(500, "Failed to calculate time slots")

@receptionist_bp.post("/book-slot")
def book_slot():
    data = request.get_json(silent=True) or {}
    if "patient_id" not in data or "doctor_id" not in data or "appointment_datetime" not in data:
        return _error(400, "Missing required fields")
    
    priority = int(data.get("priority_level", 3))
    pat_type = data.get("initial_patient_type", "General")
    if pat_type == "Critical":
        priority = 1
        
    appt_dt = data["appointment_datetime"]
    if not slot_allocator.is_slot_available(data["doctor_id"], appt_dt, priority_level=priority):
        return _error(400, "The requested time slot is occupied or outside permitted scheduling hours (10:00 AM - 12:00 PM, 2:00 PM - 6:00 PM).")

    appointment_data = {
        "patient_id": data["patient_id"],
        "doctor_id": data["doctor_id"],
        "receptionist_id": session.get("user_id"),
        "booked_by": "Receptionist",
        "appointment_datetime": appt_dt,
        "priority_level": priority,
        "initial_patient_type": pat_type
    }
    try:
        aid, displaced_id = create_appointment(appointment_data)
        # Future appointment: don't push to active live priority queue until day of visit.
        return jsonify(appointment_id=aid, displaced_appointment_id=displaced_id), 201
    except Exception:
        return _error(500, "Failed to book future time slot")


@receptionist_bp.get("/pending-requests")
def get_pending():
    """Return all Pending online appointments awaiting receptionist approval."""
    try:
        items = get_pending_requests()
        return jsonify(requests=items)
    except Exception:
        return _error(500, "Failed to fetch pending requests")


@receptionist_bp.post("/approve/<string:appointment_id>")
def approve(appointment_id):
    """Approve a pending appointment → status becomes Queued, pushed to priority queue."""
    try:
        rec_id = session.get("user_id")
        approve_appointment(appointment_id, rec_id)
        # Fetch full appointment so we can enqueue it properly
        appt = get_appointment_by_id(appointment_id)
        if appt:
            priority_queue.push(appointment_id, appt["priority_level"], appt["doctor_id"])
            load_balancer.increment_load(appt["doctor_id"])
        return jsonify(message="Appointment approved and queued", appointment_id=appointment_id)
    except Exception as e:
        return _error(500, f"Failed to approve appointment: {str(e)}")


@receptionist_bp.post("/reject/<string:appointment_id>")
def reject(appointment_id):
    """Reject (cancel) a pending appointment."""
    try:
        update_appointment_status(appointment_id, "Cancelled")
        return jsonify(message="Appointment cancelled", appointment_id=appointment_id)
    except Exception:
        return _error(500, "Failed to reject appointment")


@receptionist_bp.get("/suggest-reschedule/<string:appointment_id>")
def suggest_reschedule(appointment_id):
    """Suggest the next closest available time slot for the displaced/cancelled patient."""
    from datetime import datetime, timedelta
    try:
        appt = get_appointment_by_id(appointment_id)
        if not appt:
            return _error(404, "Appointment not found")
        
        doctor_id = appt["doctor_id"]
        appt_datetime_str = appt["appointment_datetime"]
        
        # Parse the appointment datetime
        try:
            dt = datetime.strptime(appt_datetime_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            dt = datetime.strptime(appt_datetime_str[:19], "%Y-%m-%dT%H:%M:%S")
            
        current_date = dt.date()
        priority = int(appt.get("priority_level", 3))
        
        # Search up to 7 subsequent days
        suggested_slot = None
        for i in range(7):
            date_str = current_date.strftime("%Y-%m-%d")
            slots = slot_allocator.find_free_slots(doctor_id, date_str, priority_level=priority)
            free_slots = [s for s in slots if not s["occupied"]]
            if free_slots:
                # If checking the same day, prioritize slots that start after the cancelled slot's time
                if date_str == dt.strftime("%Y-%m-%d"):
                    after_slots = [s for s in free_slots if s["start"] >= dt.strftime("%H:%M")]
                    if after_slots:
                        suggested_slot = {
                            "date": date_str,
                            "start": after_slots[0]["start"],
                            "end": after_slots[0]["end"]
                        }
                        break
                suggested_slot = {
                    "date": date_str,
                    "start": free_slots[0]["start"],
                    "end": free_slots[0]["end"]
                }
                break
            current_date += timedelta(days=1)
            
        if suggested_slot:
            return jsonify(
                appointment_id=appointment_id,
                doctor_id=doctor_id,
                patient_id=appt["patient_id"],
                patient_name=appt.get("patient_name", "Patient"),
                suggested_date=suggested_slot["date"],
                suggested_start=suggested_slot["start"],
                suggested_end=suggested_slot["end"]
            )
        else:
            return _error(404, "No available slots found within the next 7 days.")
    except Exception as e:
        return _error(500, f"Error suggesting reschedule: {str(e)}")
