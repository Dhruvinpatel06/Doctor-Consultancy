# Doctor Consulting System — Implementation Plan

## Project Overview
A professional-grade **Doctor Consulting System (DCS)** for high-efficiency patient management.
End-to-end flow: **Online/Receptionist Booking → Triage → Priority Queue → Doctor Consultation → Digital Prescription → Pharmacy Dispensing → Unified Billing → Reports.**

---

## Technology Stack
| Layer | Technology | Purpose |
|---|---|---|
| Frontend | HTML5, CSS3, Vanilla JS | Role-based dashboards, real-time queue |
| Backend | Python 3.x + Flask | RESTful API, business logic |
| Database | Oracle SQL Plus | Relational storage, constraints, integrity |
| DB Driver | `oracledb` (Thin Mode) | Python ↔ Oracle connectivity |

---

## Architecture Overview
```
[ Browser ] ←── Fetch API ──→ [ Flask Routes ] ←── oracledb ──→ [ Oracle DB ]
                                      ↑
                               [ core_logic/ ]
                          (Priority Queue, Trie, LRU, etc.)
```

---

## Final Project Structure
```
DoctorConsultingSystem/
├── run.py                        # Flask entry point
├── config.py                     # DB credentials & DSN
├── requirements.txt              # pip dependencies
├── database/
│   ├── __init__.py
│   └── connection.py             # Connection pool + helpers
├── core_logic/
│   ├── __init__.py
│   ├── priority_queue.py         # Max-Heap: patient triage
│   ├── trie_search.py            # Trie: medicine autocomplete
│   ├── lru_cache.py              # LRU Cache: patient history
│   ├── load_balancer.py          # Min-Heap: doctor assignment
│   └── time_slot_allocator.py   # Sliding Window: scheduling
├── models/
│   ├── patient.py
│   ├── doctor.py
│   ├── appointment.py

│   ├── prescription.py
│   ├── medicine.py
│   ├── bill.py
│   └── medical_record.py
├── app/
│   ├── __init__.py               # Flask app factory + blueprints
│   ├── routes_patient.py
│   ├── routes_receptionist.py
│   ├── routes_doctor.py
│   ├── routes_pharmacist.py
│   └── routes_reports.py
├── static/
│   ├── css/
│   │   ├── style.css             # Global styles
│   │   └── dashboard.css        # Role dashboard styles
│   └── js/
│       ├── main.js               # API helpers, shared utils
│       ├── queue_manager.js      # Live queue rendering
│       └── autocomplete.js      # Medicine search (Trie-backed)
└── templates/
    ├── base.html
    ├── index.html                # Role selection landing page
    ├── patient_dashboard.html
    ├── receptionist_dashboard.html
    ├── doctor_dashboard.html
    ├── pharmacist_dashboard.html
    └── reports.html
```

---

## Database Schema — 11 Tables (COMPLETE ✅)
> `hospital_schema.sql` and `insert_sample_data.sql` are already written and verified.

| Table | Key Columns | Notes |
|---|---|---|
| DEPARTMENT | dept_id (PK), dept_name, location | 3 departments seeded |
| DOCTOR | doctor_id (PK), name, specialization, phone, license_no, dept_id (FK) | 4 doctors seeded |
| RECEPTIONIST | receptionist_id (PK), name, phone, shift | 1 receptionist seeded |
| PHARMACIST | pharmacist_id (PK), name, phone, license_no, dept_id (FK) | 1 pharmacist seeded |
| PATIENT | patient_id (PK), name, dob, gender, blood_group, phone, address, registration_date | 6 patients seeded |
| APPOINTMENT | appointment_id (PK), datetime, status, priority_level (1-5), initial_patient_type, vitals (spo2/bp/weight), booked_by, patient_id (FK), doctor_id (FK), receptionist_id (FK) | 8 appointments seeded |
| PRESCRIPTION | prescription_id (PK), date, patient_id (FK), doctor_id (FK), appointment_id (FK) | 5 prescriptions seeded |
| PRESCRIPTION_DETAIL | (prescription_id, medicine_id) composite PK, quantity, dosage_form, dosage, frequency, duration_days | 8 entries seeded |
| MEDICAL_RECORD | record_id (PK), diagnosis, treatment, date, patient_id (FK), appointment_id (FK) | 5 records seeded |
| MEDICINE | medicine_id (PK), medicine_name, stock_qty, unit_price, expiry_date, pharmacist_id (FK) | 8 medicines seeded |
| BILL | bill_id (PK), total_amount, date, patient_id (FK), appointment_id (FK) | 5 bills seeded |

---

## Advanced Data Structures
| Feature | DS Used | Complexity | Purpose |
|---|---|---|---|
| Patient Triage | Max-Heap | O(log N) | Critical patients auto-bubble to top |
| Doctor Override | Hash Map | O(1) | Doctor pulls any patient instantly |
| Medicine Search | Trie | O(L) | Real-time autocomplete as doctor types |
| History Retrieval | LRU Cache | O(1) | Instant re-access of recent patient files |
| Doctor Assignment | Min-Heap | O(log N) | Auto-assign least-busy doctor |
| Time Scheduling | Sliding Window | O(N) | Find free 5–25 min slots in doctor's day |

---

## Status Tracker
| Phase | Description | Status |
|---|---|---|
| Phase 0 | Requirements & Business Logic | ✅ Done |
| Phase 1 | Database Schema + Seed Data | ✅ Done (corrected & verified) |
| Phase 2 | Backend Infrastructure | ✅ Done |
| Phase 3 | Models (DAL) | ✅ Done |
| Phase 4 | Algorithmic Core (DS) | ✅ Done |
| Phase 5A | Backend Routes + Frontend (Patient) | 🔲 Next |
| Phase 5B | Backend Routes + Frontend (Receptionist) | 🔲 Pending |
| Phase 5C | Backend Routes + Frontend (Doctor) | 🔲 Pending |
| Phase 5D | Backend Routes + Frontend (Pharmacist) | 🔲 Pending |
| Phase 5E | Backend Routes + Frontend (Reports) | 🔲 Pending |
| Phase 6 | Integration Testing & Error Handling | 🔲 Pending |

---

---

# PHASE 0 — Requirements & Business Logic ✅ COMPLETE

1. Dual entry: patient books online OR receptionist books on their behalf.
2. Receptionist records vitals (SpO2, BP, weight) and sets priority before queue entry.
3. Priority mapping: `Critical (1)` → `Major (2)` → `General (3–5)`.
4. Prescription creation atomically writes to PRESCRIPTION + PRESCRIPTION_DETAIL + MEDICAL_RECORD.
5. Doctor can override queue to pull any patient using O(1) hash map lookup.
6. Single BILL entity covers consultation + medicines (no payment detail entity).

---

# PHASE 1 — Database Foundation ✅ COMPLETE

## Files
| File | Purpose |
|---|---|
| `hospital_schema.sql` | DROP + CREATE all 11 tables + 5 sequences |
| `insert_sample_data.sql` | Seed data (3+4+3+2+6+8+8+5+5+5+8 rows) |
| `verify_schema.sql` | 10-point verification query suite |

## Bugs Fixed vs Original
| # | Issue | Fix Applied |
|---|---|---|
| 1 | `PRESCRIPTION.date` — Oracle reserved word | Renamed to `prescription_date` |
| 2 | `MEDICAL_RECORD.date` — Oracle reserved word | Renamed to `record_date` |
| 3 | `BILL.date` — Oracle reserved word | Renamed to `bill_date` |
| 4 | `MEDICINE CHECK (expiry_date >= SYSDATE)` — fails on static seed data | Removed; enforced in app layer |
| 5 | Prescriptions/bills seeded for Queued appointments (APP003) | Moved APP003/APP006 to future dates; only Completed appointments get prescriptions/bills |
| 6 | `MEDICAL_RECORD` record_id clashed visually with `RECEPTIONIST` receptionist_id naming | record_id prefix changed to `MRC` |
| 7 | No sequences for PK generation at runtime | Added 5 sequences (patient, appointment, prescription, record, bill) |
| 8 | No DROP guards — schema couldn't be re-run cleanly | Added `BEGIN EXECUTE IMMEDIATE 'DROP...' EXCEPTION WHEN OTHERS THEN NULL; END;` blocks |

## How to Deploy
```sql
-- In SQL Plus:
@hospital_schema.sql
@insert_sample_data.sql
@verify_schema.sql
```

## Expected Verification Output
| Table | Rows |
|---|---|
| DEPARTMENT | 3 |
| DOCTOR | 4 |
| PATIENT | 6 |
| APPOINTMENT | 8 |
| MEDICINE | 8 |
| PRESCRIPTION | 5 |
| MEDICAL_RECORD | 5 |
| BILL | 5 |
| PRESCRIPTION_DETAIL | 8 |

## Key Constraints Enforced at DB Level
- `status IN ('Queued','In-Consultation','Completed','Cancelled','No-Show')`
- `priority_level BETWEEN 1 AND 5`
- `initial_patient_type IN ('General','Major','Critical')`
- `booked_by IN ('Online','Receptionist')`
- `dosage_form IN ('Tablet','Liquid','Injection','Other')`
- `stock_qty >= 0`, `unit_price >= 0`
- `gender IN ('Male','Female','Other')`
- `blood_group IN ('A+','A-','B+','B-','AB+','AB-','O+','O-')`
- `shift IN ('Morning','Evening','Night')`
- All FK relationships named explicitly (e.g., `fk_appt_patient`, `fk_presc_doctor`)

---

# PHASE 2 — Backend Infrastructure

**Files to create:** `config.py`, `database/connection.py`, `database/__init__.py`, `app/__init__.py`, `run.py`, `requirements.txt`

### 2.1 — `requirements.txt`
```
flask
oracledb
```

### 2.2 — `config.py`
```python
DB_USER = "<your_oracle_username>"
DB_PASS = "<your_oracle_password>"
DB_DSN  = "localhost:1521/XE"   # adjust service name as needed
```

### 2.3 — `database/connection.py`
- Initialize `oracledb` thin mode on import.
- Create a connection pool (`oracledb.create_pool`) with `min=2, max=10`.
- Expose `get_connection()` — returns a pooled connection.
- Expose `execute_query(sql, params)` — returns list of dicts (column-mapped rows).
- Expose `execute_transaction(sql_params_list)` — runs multiple statements atomically; commits on success, rolls back on any error.

### 2.4 — `app/__init__.py`
- Flask application factory `create_app()`.
- Registers all 5 blueprints (patient, receptionist, doctor, pharmacist, reports).
- Returns the configured `app` object.

### 2.5 — `run.py`
```python
from app import create_app
app = create_app()
if __name__ == '__main__':
    app.run(debug=True)
```

**Test after Phase 2:**
```bash
python -c "from database.connection import execute_query; print(execute_query('SELECT COUNT(*) cnt FROM PATIENT', {}))"
# Expected: [{'CNT': 6}]
```

---

# PHASE 3 — Models (Data Access Layer)

**One file per logical domain. All functions return dicts (never raw tuples).**

### `models/patient.py`
| Function | SQL Operation | Returns |
|---|---|---|
| `register_patient(data)` | INSERT INTO PATIENT | `patient_id` |
| `get_patient_by_id(pid)` | SELECT by PK | dict or None |
| `get_patient_history(pid)` | JOIN MEDICAL_RECORD + APPOINTMENT | list of dicts |
| `search_patient(query)` | SELECT WHERE name LIKE or patient_id = | list of dicts |

### `models/doctor.py`
| Function | SQL Operation | Returns |
|---|---|---|
| `get_all_doctors()` | SELECT all with dept name | list of dicts |
| `get_doctor_by_id(did)` | SELECT by PK | dict |
| `get_doctor_workload(did)` | COUNT queued appointments | int |

### `models/appointment.py`
| Function | SQL Operation | Returns |
|---|---|---|
| `create_appointment(data)` | INSERT INTO APPOINTMENT | `appointment_id` |
| `get_queued_appointments(doctor_id)` | SELECT WHERE status='Queued' ORDER BY priority_level | list of dicts |
| `update_appointment_status(appt_id, status)` | UPDATE status | bool |
| `update_vitals_and_priority(appt_id, vitals, priority)` | UPDATE vitals + priority_level | bool |

### `models/prescription.py`
| Function | SQL Operation | Returns |
|---|---|---|
| `create_full_prescription(data)` | Atomic: INSERT PRESCRIPTION + PRESCRIPTION_DETAIL rows + MEDICAL_RECORD | `prescription_id` |
| `get_prescription_by_id(pid)` | JOIN PRESCRIPTION + PRESCRIPTION_DETAIL + MEDICINE | dict with medicines list |
| `get_pending_prescriptions()` | LEFT JOIN BILL, WHERE bill is NULL | list of dicts |

### `models/medicine.py`
| Function | SQL Operation | Returns |
|---|---|---|
| `get_all_medicines()` | SELECT all | list of dicts |
| `search_medicine(prefix)` | SELECT WHERE medicine_name LIKE prefix% | list of dicts |
| `check_stock(med_id, qty)` | SELECT stock_qty | bool |
| `deduct_stock(med_id, qty)` | UPDATE stock_qty = stock_qty - qty | bool |

### `models/bill.py`
| Function | SQL Operation | Returns |
|---|---|---|
| `generate_bill(data)` | INSERT INTO BILL | `bill_id` |
| `get_bill_by_appointment(appt_id)` | SELECT by appointment_id | dict |

### `models/medical_record.py`
| Function | SQL Operation | Returns |
|---|---|---|
| `get_records_by_patient(pid)` | SELECT all records for patient | list of dicts |

**Test after Phase 3:**
```python
from models.patient import get_patient_by_id
print(get_patient_by_id('PAT001'))  # Should return Ramesh Patel's dict

from models.appointment import get_queued_appointments
print(get_queued_appointments(None))  # Should return APP003, APP006
```

---

# PHASE 4 — Algorithmic Core

**All DS classes are in-memory singletons initialized at app startup.**

### 4.1 — `core_logic/priority_queue.py` — Max-Heap
```
PatientPriorityQueue:
  - push(appointment_id, priority_level, timestamp)  → O(log N)
  - pop_highest()                                     → O(log N)  returns appointment_id
  - get_all_sorted()                                  → O(N log N) returns sorted list
  - remove(appointment_id)                            → O(N) mark-deleted (lazy removal)
  - _heap: list of (-priority, timestamp, appt_id)   # negated for max-heap via heapq
```

### 4.2 — `core_logic/trie_search.py` — Prefix Trie
```
MedicineTrie:
  - insert(medicine_name, medicine_id)   → O(L)
  - search(prefix)                       → O(L + results)  returns list of matches
  - load_from_db()                       → bulk insert all medicines on startup
```

### 4.3 — `core_logic/lru_cache.py` — LRU Cache
```
LRUCache(capacity=50):
  - get(patient_id)        → O(1)  returns cached history or None
  - put(patient_id, data)  → O(1)  stores history, evicts LRU if full
  - Uses OrderedDict internally
```

### 4.4 — `core_logic/load_balancer.py` — Min-Heap
```
DoctorLoadBalancer:
  - initialize(doctors_list)             → builds heap from DB workload counts
  - get_least_busy_doctor()              → O(log N)  returns doctor_id
  - increment_load(doctor_id)            → O(log N)
  - decrement_load(doctor_id)            → O(log N)
```

### 4.5 — `core_logic/time_slot_allocator.py` — Sliding Window
```
TimeSlotAllocator:
  - load_schedule(doctor_id, date)       → fetches booked slots from DB
  - find_free_slots(duration_min=15)     → O(N) sliding window over 09:00–17:00
  - returns list of available (start, end) time tuples
```

**Test after Phase 4:**
```python
from core_logic.priority_queue import PatientPriorityQueue
pq = PatientPriorityQueue()
pq.push('APP006', 5, 1)   # General
pq.push('APP003', 2, 2)   # Major
pq.push('APP002', 1, 3)   # Critical
print(pq.pop_highest())   # Should print APP002
```

---

# PHASE 5A — Patient Module (Backend + Frontend)

**Build backend route + frontend page together. Test before moving to next module.**

## Backend — `app/routes_patient.py`
Blueprint prefix: `/api/patient`

| Method | Endpoint | Logic |
|---|---|---|
| POST | `/register` | Validate → `patient.register_patient()` → return `{patient_id}` |
| GET | `/<patient_id>` | `patient.get_patient_by_id()` → return patient dict |
| GET | `/<patient_id>/history` | Check LRU cache → on miss call `patient.get_patient_history()` → cache → return |
| POST | `/book-appointment` | Validate doctor exists → `appointment.create_appointment(booked_by='Online')` → push to priority queue → return `{appointment_id}` |
| GET | `/doctors` | `doctor.get_all_doctors()` → return list for dropdown |

## Frontend — `templates/patient_dashboard.html`
Sections (tab-based layout):
1. **Register** — form: name, DOB, gender, blood_group, phone, address → POST `/api/patient/register` → show generated patient_id
2. **Book Appointment** — input patient_id → load doctor dropdown from `/api/patient/doctors` → complaint textarea → POST `/api/patient/book-appointment`
3. **My Appointments** — input patient_id → GET `/api/patient/<id>` → show appointments table (status badge colored by status)
4. **My History** — input patient_id → GET `/api/patient/<id>/history` → show medical records

**JS in `static/js/main.js`:**
- `apiFetch(endpoint, options)` — fetch wrapper with JSON parse + error handling
- `showToast(message, type)` — success/error notification (top-right toast)
- `formatDate(str)` — Oracle date string → readable DD-Mon-YYYY

**Test Phase 5A:**
- Register new patient → verify row in PATIENT via SQL Plus
- Book appointment → verify APPOINTMENT row with status='Queued', booked_by='Online'
- View history → verify LRU cache hit on second request (add console.log in route)

---

# PHASE 5B — Receptionist Module (Backend + Frontend)

## Backend — `app/routes_receptionist.py`
Blueprint prefix: `/api/receptionist`

| Method | Endpoint | Logic |
|---|---|---|
| GET | `/patients/search?q=` | `patient.search_patient(q)` → return matches |
| POST | `/book-walkin` | Create patient if new → `appointment.create_appointment(booked_by='Receptionist')` → push to queue |
| POST | `/triage` | `appointment.update_vitals_and_priority(appt_id, vitals, priority)` → re-push to priority queue with new priority → return updated queue |
| GET | `/queue` | `priority_queue.get_all_sorted()` → enrich with patient/doctor names from DB → return |
| GET | `/doctors` | `doctor.get_all_doctors()` → return list |
| GET | `/auto-assign` | `load_balancer.get_least_busy_doctor()` → return doctor_id + name |
| GET | `/time-slots/<doctor_id>/<date>` | `time_slot_allocator.load_schedule()` → `find_free_slots()` → return available slots |
| POST | `/book-slot` | `appointment.create_appointment()` with specific datetime → return appointment_id |

## Frontend — `templates/receptionist_dashboard.html`
Sections:
1. **Patient Lookup** — search bar → GET `/api/receptionist/patients/search?q=` → show results with "Select" button
2. **Walk-in Booking** — patient details form + doctor dropdown + auto-assign button → POST `/api/receptionist/book-walkin`
3. **Triage** — appointment_id input + SpO2 + BP + Weight + priority dropdown (Critical/Major/General) → POST `/api/receptionist/triage`
4. **Live Queue** — auto-refreshes every 10s via `queue_manager.js` → shows priority badge (red=Critical, orange=Major, green=General), patient name, complaint, vitals
5. **Time Slot Booking** — doctor dropdown + date picker → GET time slots → show available slots → book selected slot

**JS additions in `static/js/queue_manager.js`:**
- `loadReceptionistQueue()` — fetches `/api/receptionist/queue`, renders queue table
- `startQueueRefresh(intervalMs)` — setInterval wrapper

**Test Phase 5B:**
- Triage APP003 as Critical → verify priority_level updated in DB → verify it moves to top of queue
- Auto-assign doctor → verify least-busy doctor returned
- Book time slot → verify APPOINTMENT created with correct datetime

---

# PHASE 5C — Doctor Module (Backend + Frontend)

## Backend — `app/routes_doctor.py`
Blueprint prefix: `/api/doctor`

| Method | Endpoint | Logic |
|---|---|---|
| GET | `/list` | `doctor.get_all_doctors()` → return for doctor selector |
| GET | `/queue/<doctor_id>` | `priority_queue.get_all_sorted()` filtered by doctor → enrich with patient data |
| POST | `/call-next` | `priority_queue.pop_highest()` → `appointment.update_status('In-Consultation')` → `load_balancer.increment_load()` → return patient data |
| POST | `/override/<appointment_id>` | Hash map O(1) lookup → `priority_queue.remove(appt_id)` → re-push with priority=0 (highest) → return confirmation |
| POST | `/consult` | `prescription.create_full_prescription()` (atomic: PRESCRIPTION + PRESCRIPTION_DETAIL + MEDICAL_RECORD) → `appointment.update_status('Completed')` → `load_balancer.decrement_load()` → return prescription_id |
| GET | `/patient/<patient_id>/records` | Check LRU cache → on miss `medical_record.get_records_by_patient()` → cache result → return |

## Frontend — `templates/doctor_dashboard.html`
Two-panel layout:
- **Left Panel — Priority Queue:**
  - Doctor selector dropdown (load from `/api/doctor/list`)
  - Live queue list (auto-refresh 10s via `queue_manager.js`)
  - Each card: patient name, priority badge, complaint, vitals (SpO2/BP/weight)
  - "Call Next" button → POST `/api/doctor/call-next`
  - "Override" button per card → POST `/api/doctor/override/<appt_id>`
- **Right Panel — Consultation Form** (hidden until patient called):
  - Patient info header (name, age, blood group)
  - Diagnosis textarea
  - Treatment textarea
  - Medicine search input (autocomplete via `autocomplete.js`) → add medicine rows
  - Each medicine row: medicine_id (hidden), quantity, dosage_form dropdown, dosage text, frequency, duration_days
  - "Add Medicine" button, "Remove" per row
  - "Complete Consultation" button → POST `/api/doctor/consult`

**JS additions in `static/js/queue_manager.js`:**
- `loadDoctorQueue(doctorId)` — fetches `/api/doctor/queue/<doctorId>`, renders cards
- `callNext(doctorId)` — POST call-next, refreshes queue, shows consultation panel
- `overridePatient(apptId)` — POST override, refreshes queue

**JS in `static/js/autocomplete.js`:**
- `initMedicineSearch(inputEl, dropdownEl, onSelect)` — debounced 300ms input listener
- Calls `/api/pharmacist/medicine/search?q=<prefix>` → renders dropdown
- `onSelect(medicine)` — callback to add medicine row to prescription form

**Test Phase 5C:**
- Call next on queue with Critical + General → verify Critical is called first
- Override a General patient → verify they move to top
- Complete consultation → verify PRESCRIPTION, PRESCRIPTION_DETAIL, MEDICAL_RECORD rows created atomically
- Simulate DB error mid-prescription → verify rollback (no partial rows)

---

# PHASE 5D — Pharmacist Module (Backend + Frontend)

## Backend — `app/routes_pharmacist.py`
Blueprint prefix: `/api/pharmacist`

| Method | Endpoint | Logic |
|---|---|---|
| GET | `/prescriptions/pending` | `prescription.get_pending_prescriptions()` (LEFT JOIN BILL, WHERE bill IS NULL) → return list |
| GET | `/prescription/<prescription_id>` | `prescription.get_prescription_by_id()` → return full detail with medicines + current stock |
| GET | `/medicine/search?q=` | `trie_search.search(q)` → return matching medicines list |
| POST | `/dispense` | For each medicine: `medicine.check_stock()` → if insufficient return error → `medicine.deduct_stock()` (atomic) → mark prescription dispensed |
| POST | `/bill` | `bill.generate_bill(appt_id, total_amount)` → return `{bill_id, total_amount}` |

## Frontend — `templates/pharmacist_dashboard.html`
Sections:
1. **Pending Prescriptions** — table: patient name, doctor, date, prescription_id → "View" button
2. **Prescription Detail** (expandable panel):
   - Medicine list: name, prescribed qty, current stock (red if stock < qty)
   - Consultation fee input (default 500)
   - Auto-calculated total (consultation + sum of medicine costs)
   - "Dispense & Generate Bill" button → POST `/api/pharmacist/dispense` then POST `/api/pharmacist/bill`
3. **Bill Receipt** (shown after billing):
   - Patient name, date, itemized list (consultation fee + each medicine × qty × unit_price), total

**Test Phase 5D:**
- Dispense PRE003 → verify MED006 stock_qty decreased in DB
- Try dispensing with stock=0 → verify error returned, no stock change
- Generate bill → verify BILL row created with correct total

---

# PHASE 5E — Reports Module (Backend + Frontend)

## Backend — `app/routes_reports.py`
Blueprint prefix: `/api/reports`

| Method | Endpoint | Logic |
|---|---|---|
| GET | `/patient/<patient_id>` | Aggregate: total visits, total billed, prescriptions list, medical history |
| GET | `/doctor/<doctor_id>` | Aggregate: total consultations, breakdown by priority_level, patient list |
| GET | `/daily` | WHERE appointment_datetime = TRUNC(SYSDATE): total, completed, queued, revenue |
| GET | `/medicine/stock` | All medicines with stock_qty; flag `low_stock: true` if stock_qty < 50 |

## Frontend — `templates/reports.html`
Four tabs:
1. **Patient Report** — patient_id input → show summary card + history table
2. **Doctor Report** — doctor dropdown → show stats + consultation table
3. **Daily Summary** — auto-loads today's stats on page open; shows KPI cards (total, completed, revenue)
4. **Medicine Stock** — table with stock levels; low-stock rows highlighted in red

**Test Phase 5E:**
- Patient report for PAT001 → verify 3 visits (APP001, APP007 completed + APP008 cancelled)
- Daily report → verify counts match DB
- Stock report → verify MED002 (280 qty) not flagged, any medicine with qty < 50 flagged

---

# PHASE 6 — Integration Testing & Error Handling

## 6.1 — Full End-to-End Workflow Test
Follow this exact sequence:
1. Register new patient (PAT007) via patient dashboard → verify in DB
2. Patient books appointment with DOC001 → verify APPOINTMENT status='Queued', booked_by='Online'
3. Receptionist triages: SpO2=91, BP=150/95, weight=80, priority=Critical → verify priority_level=1 in DB
4. Doctor dashboard shows PAT007 at top of queue
5. Doctor calls next → status='In-Consultation'
6. Doctor completes consultation: diagnosis + 2 medicines → verify PRESCRIPTION + 2 PRESCRIPTION_DETAIL + MEDICAL_RECORD rows
7. Pharmacist dispenses → verify stock decreased for both medicines
8. Bill generated → verify BILL row with correct total
9. Reports: patient report shows new visit; daily report shows updated revenue

## 6.2 — Priority Queue Correctness Test
```
Add: General (priority=3) → Major (priority=2) → Critical (priority=1)
Call Next 3 times → must come out in order: Critical, Major, General
Override: call override on General while Critical is in queue → General must come next
```

## 6.3 — Transaction Rollback Test
- Temporarily break `create_full_prescription()` after PRESCRIPTION insert
- Verify: no PRESCRIPTION row, no MEDICAL_RECORD row (full rollback)
- Fix and retry → all 3 rows created

## 6.4 — Trie Autocomplete Test
- Type "Par" → "Paracetamol 500mg" appears
- Type "Ibu" → "Ibuprofen 400mg" appears
- Type "xyz" → empty results, no crash

## 6.5 — Error Handling Checklist
| Scenario | Expected Behavior |
|---|---|
| Duplicate patient_id on register | HTTP 409, JSON error message |
| Book appointment with non-existent doctor_id | HTTP 404, JSON error message |
| Dispense medicine with insufficient stock | HTTP 400, JSON error with medicine name |
| Invalid priority_level (e.g., 6) | HTTP 400, validation error |
| Oracle DB connection failure | HTTP 500, generic error (no traceback exposed) |
| Missing required form fields | HTTP 400, field-level validation errors |

---

## Workflow Summary
```
Patient registers → Books appointment (Online) OR Receptionist books (Walk-in)
       ↓
Receptionist records vitals (SpO2, BP, weight) → Sets priority → Enters Priority Queue
       ↓
Priority Queue (Max-Heap) → Critical always at top
       ↓
Doctor calls next patient → Consultation → Writes Prescription (medicines + dosage)
       ↓
Pharmacist dispenses medicines → Checks stock → Deducts stock
       ↓
Bill generated (consultation fee + medicine costs) → Single BILL entity
       ↓
Reports: Patient history | Doctor stats | Daily summary | Medicine stock
```

---

## Key Implementation Rules
1. **Database first** — never bypass DB constraints; enforce at both DB and API layer.
2. **Atomic transactions** — prescription creation and stock deduction must use `execute_transaction()` with rollback.
3. **DS always in sync** — whenever an appointment status changes in DB, update the in-memory priority queue.
4. **No raw tuples** — all model functions return dicts; use `cursor.rowfactory` or manual column mapping.
5. **No DB calls from frontend** — all data flows through Flask API only.
6. **Error responses** — always return `{"error": "message"}` JSON with appropriate HTTP status code.
7. **Trie loaded at startup** — `MedicineTrie.load_from_db()` called once in `create_app()`.
8. **LRU cache invalidated** — when a new medical record is created for a patient, evict that patient from LRU cache.
