"""
app/routes_patient.py
─────────────────────
Flask Blueprint: /api/patient

Implements all 5 patient-facing endpoints required by Phase 5A:
  POST  /register              — patient registration
  GET   /<patient_id>          — patient profile lookup
  GET   /<patient_id>/history  — medical history with LRU caching
  POST  /book-appointment      — online appointment booking
  GET   /doctors               — list all doctors for booking dropdown

HTTP status codes follow requirements.md exactly:
  201 (created), 400 (bad input), 404 (not found), 409 (duplicate), 500 (server error)
"""

from flask import Blueprint, request, jsonify, session
from models.patient import get_patient_by_id, get_patient_history
from models.doctor import get_doctor_by_id, get_all_doctors
from models.appointment import create_appointment, get_appointment_by_id
from core_logic import priority_queue, history_cache, load_balancer
import oracledb

patient_bp = Blueprint("patient", __name__, url_prefix="/api/patient")


# ── Helper ─────────────────────────────────────────────────────────────────────

def _error(status_code, message):
    """Return a consistent JSON error response."""
    return jsonify(error=message), status_code


# ── Endpoints ──────────────────────────────────────────────────────────────────


@patient_bp.get("/<string:patient_id>")
def get_profile(patient_id):
    """
    Retrieve a patient's profile by patient_id.

    Success → 200 with patient dict
    Not found  → 404
    """
    patient = get_patient_by_id(patient_id)
    if patient is None:
        return _error(404, "Patient not found")

    from models.patient import get_patient_appointments
    patient["appointments"] = get_patient_appointments(patient_id)

    return jsonify(patient), 200


@patient_bp.get("/<string:patient_id>/history")
def get_history(patient_id):
    """
    Retrieve a patient's medical history.
    Served from the LRU cache on cache-hit; on miss the DB is queried
    and the result is stored in the cache before returning.

    Cache hit → 200 with cached history (no DB call)
    Cache miss, patient found → 200 after DB query + cache store
    Cache miss, patient not found → 404
    Empty history → 200 with []  (empty list, patient exists)
    """
    # ── Verify patient exists first ────────────────────────────────────────────
    patient = get_patient_by_id(patient_id)
    if patient is None:
        return _error(404, "Patient not found")

    # ── LRU cache lookup ───────────────────────────────────────────────────────
    cached = history_cache.get(patient_id)
    if cached is not None:
        history = cached
    else:
        # ── Cache miss — query DB and store in cache ───────────────────────────────
        history = get_patient_history(patient_id)
        history_cache.put(patient_id, history)

    # ── RBAC Data Minimization ─────────────────────────────────────────────────
    role = session.get("role")
    if role not in ("doctor", "patient"):
        filtered_history = []
        for record in history:
            filtered_record = record.copy()
            for field in ["diagnosis", "treatment", "vitals_spo2", "vitals_bp", "vitals_weight", "initial_complaint"]:
                filtered_record.pop(field, None)
            filtered_history.append(filtered_record)
        return jsonify(filtered_history), 200

    return jsonify(history), 200


@patient_bp.post("/book-appointment")
def book_appointment():
    """
    Book an appointment online.
    Validates patient and doctor existence, defaults patient_type and priority.

    Request JSON body:
        patient_id          (required)
        doctor_id           (required)
        initial_complaint         (optional, defaults "")
        initial_patient_type      (optional, defaults "General")
        priority_level            (optional, defaults 3)

    Success → 201 {"appointment_id": "APPnnn"}
    Missing patient_id or doctor_id → 400
    Doctor not found → 404
    DB error → 500
    """
    body = request.get_json(silent=True)
    if not body or not isinstance(body, dict):
        return _error(400, "Request body must be a JSON object.")

    # ── Validate required fields ───────────────────────────────────────────────
    patient_id = body.get("patient_id")
    doctor_id = body.get("doctor_id")
    if not patient_id:
        return _error(400, "Missing required field: patient_id.")
    if not doctor_id:
        return _error(400, "Missing required field: doctor_id.")
        
    if session.get("role") == "patient" and session.get("user_id") != patient_id:
        return _error(403, "Forbidden: You can only book appointments for yourself.")

    # ── Verify both patient and doctor exist ───────────────────────────────────
    patient = get_patient_by_id(patient_id)
    if patient is None:
        return _error(404, "Patient not found")

    doctor = get_doctor_by_id(doctor_id)
    if doctor is None:
        return _error(404, "Doctor not found")

    # ── Build appointment data dict ────────────────────────────────────────────
    appt_datetime = body.get("appointment_datetime")   # None = immediate walk-in
    if appt_datetime:
        from core_logic import slot_allocator
        priority = int(body.get("priority_level", 3))
        pat_type = body.get("initial_patient_type", "General")
        if pat_type == "Critical":
            priority = 1
        if not slot_allocator.is_slot_available(doctor_id, appt_datetime, priority_level=priority):
            return _error(400, "The requested time slot is occupied or outside permitted scheduling hours (10:00 AM - 12:00 PM, 2:00 PM - 6:00 PM).")

    appointment_data = {
        "patient_id":          patient_id,
        "doctor_id":           doctor_id,
        "booked_by":           "Online",
        "initial_complaint":   body.get("initial_complaint", ""),
        "initial_patient_type": body.get("initial_patient_type", "General"),
        "priority_level":      body.get("priority_level", 3),
        # If a specific slot was chosen, the appointment is Pending until receptionist approves.
        # If no datetime given (immediate), status is Queued (legacy behaviour).
        "status":              "Pending" if appt_datetime else "Queued",
    }
    if appt_datetime:
        appointment_data["appointment_datetime"] = appt_datetime

    try:
        appointment_id, displaced_id = create_appointment(appointment_data)

        # Only push to the live queue if immediately queued (no pending approval needed)
        if appointment_id and not appt_datetime:
            new_appt = get_appointment_by_id(appointment_id)
            priority_level = new_appt["priority_level"] if new_appt \
                             else appointment_data["priority_level"]
            priority_queue.push(appointment_id, priority_level, doctor_id)
            load_balancer.increment_load(doctor_id)

        return jsonify(
            appointment_id=appointment_id,
            displaced_appointment_id=displaced_id,
            status="Pending" if appt_datetime else "Queued",
            message="Appointment request submitted. Awaiting receptionist approval." if appt_datetime
                    else "Appointment booked and queued."
        ), 201

    except oracledb.DatabaseError as e:
        # Instead of raising, we catch and return a JSON error
        return _error(500, f"Database error during booking: {str(e)}")

    except Exception as e:
        return _error(500, f"Internal server error: {str(e)}")


@patient_bp.get("/doctors")
def list_doctors():
    """
    Return all doctors for the booking dropdown.
    """
    doctors = get_all_doctors()
    if not doctors:
        return jsonify(doctors=[], message="No doctors available"), 200
    return jsonify(doctors=doctors), 200


@patient_bp.get("/slots/<string:doctor_id>/<string:date_str>")
def get_slots(doctor_id, date_str):
    """Return free time slots for a doctor on a given date."""
    from core_logic import slot_allocator
    try:
        slots = slot_allocator.find_free_slots(doctor_id, date_str)
        return jsonify(slots=slots)
    except Exception as e:
        from flask import current_app
        current_app.logger.error(f"Slot retrieval error: {str(e)}")
        return _error(500, "Failed to load available slots")
