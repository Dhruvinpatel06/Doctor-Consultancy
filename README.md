# Doctor Consulting System

Doctor Consulting System is a Python-based hospital management web application built with Flask and Oracle Database. It supports multi-role workflows for patients, receptionists, doctors, and pharmacists and includes appointment triage, doctor queue management, medical history caching, medicine autocomplete, prescription generation, billing, and inventory tracking.

---

## Overview

This project implements a clinic workflow engine for an outpatient setting with:

- Patient self-registration and login
- Online appointment booking and slot scheduling
- Receptionist-led walk-in registration, triage, and queue management
- Doctor queue handling, consultation flow, and prescription creation
- Pharmacist medicine lookup, billing, stock fulfillment, and printable documents
- Oracle-backed persistence with connection pooling and transactional operations
- In-memory application logic for queue priority, doctor load balancing, appointment slot allocation, medicine autocomplete, and history caching

The UI is served through Flask templates and JavaScript, while backend logic is organized into role-based blueprints and modular data access code.

---

## Features

### Patient

- Register as a new patient
- Log in and access a personal dashboard
- Browse available doctors
- Book appointments online
- View medical history and appointment records
- Check available time slots for doctors

### Receptionist

- Search and manage patient records
- Register walk-in patients
- Book appointments and schedule future slots
- Perform triage and update patient vitals
- View and manage the live queue
- Approve or reject pending online appointment requests
- View time slots and suggest rescheduling

### Doctor

- Fetch individual doctor queue
- Call the next patient based on priority
- Override queue order when needed
- Start consultations and complete patient visits
- Create prescriptions and medical records

### Pharmacist

- Autocomplete medicine search via in-memory trie
- View pending prescriptions
- Generate bills and update inventory atomically
- Print formatted prescription and invoice HTML
- Review dispensing history and inventory status

---

## Technology Stack

- Python 3
- Flask
- Oracle Database
- `oracledb` Python driver
- HTML / CSS / JavaScript for frontend templates
- In-memory data structures for:
  - Priority queue triage
  - Doctor load balancing
  - Time slot allocation
  - Medicine autocomplete trie
  - LRU cache for history

---

## Installation

### Prerequisites

- Python installed and available in `PATH`
- Oracle Database with SQL*Plus available
- Local Oracle DSN accessible, default expected: `localhost:1521/FREE`

### Install Python dependencies

From the project root:

```bat
install_requirements.bat
```

This script installs:
- `flask`
- `oracledb`

---

## Database Setup

The project includes Oracle SQL scripts and helpers for database initialization.

### Prepare the database

Run:

```bat
setup_db.bat
```

This script:
- asks for Oracle credentials
- writes `_db_helpers/db_env.bat`
- creates tables from `hospital_schema.sql`
- inserts sample seed data from `insert_sample_data.sql`
- verifies schema and data with helper scripts

### Connection configuration

`config.py` loads Oracle connection settings from environment variables:

- `DCS_DB_USER`
- `DCS_DB_PASS`
- `DCS_DB_DSN`

Defaults used if environment variables are missing:
- `system`
- `1111`
- `localhost:1521/FREE`

> Do not commit real database credentials to source control. Use `_db_helpers/db_env.bat` or environment variables.

---

## Launching the Application

Start the app from the project root:

```bat
run.bat
```

This script:
- verifies Python and package availability
- checks Oracle service connectivity
- sets environment variables
- opens the browser
- runs `python run.py`

The Flask app is hosted by default at:

```text
http://127.0.0.1:5000
```

Health check endpoint:

```text
GET /api/health
```

---

## Application Structure

```text
.
├── app/
│   ├── __init__.py
│   ├── routes_doctor.py
│   ├── routes_patient.py
│   ├── routes_pharmacist.py
│   └── routes_receptionist.py
├── core_logic/
│   ├── lru_cache.py
│   ├── load_balancer.py
│   ├── priority_queue.py
│   ├── time_slot_allocator.py
│   └── trie_search.py
├── database/
│   └── connection.py
├── models/
│   ├── appointment.py
│   ├── bill.py
│   ├── doctor.py
│   ├── medical_record.py
│   ├── medicine.py
│   ├── patient.py
│   └── prescription.py
├── static/
├── templates/
├── hospital_schema.sql
├── insert_sample_data.sql
├── install_requirements.bat
├── setup_db.bat
├── run.bat
├── run.py
└── config.py
```

### Core modules

- `app/__init__.py`
  - Creates the Flask application
  - Registers blueprints
  - Configures request authorization and error handling
  - Initializes logging
  - Starts in-memory singletons

- `database/connection.py`
  - Creates and manages an Oracle connection pool
  - Provides query and transaction helpers
  - Normalizes Oracle results into Python dictionaries

- `models/`
  - Implements database access for each domain entity
  - Uses Oracle SQL with named bind parameters
  - Wraps inserts, updates, deletes, and queries

- `core_logic/`
  - `priority_queue.py` manages clinic triage queue priority
  - `load_balancer.py` tracks doctor workloads
  - `time_slot_allocator.py` generates and validates appointment slots
  - `trie_search.py` provides medicine autocomplete
  - `lru_cache.py` caches patient history for faster repeated access

---

## API Summary

The backend exposes REST-style JSON endpoints.

### Authentication
- `POST /api/login`
- `POST /api/logout`
- `GET /logout`
- `POST /api/register-patient`

### Health & Search
- `GET /api/health`
- `GET /api/search?q=<term>`

### Patient Endpoints
- `GET /api/patient/<patient_id>`
- `GET /api/patient/<patient_id>/history`
- `POST /api/patient/book-appointment`
- `GET /api/patient/doctors`
- `GET /api/patient/slots/<doctor_id>/<date>`

### Receptionist Endpoints
- `GET /api/receptionist/patients/search`
- `DELETE /api/receptionist/patients/<patient_id>`
- `POST /api/receptionist/book-walkin`
- `POST /api/receptionist/triage`
- `GET /api/receptionist/queue`
- `GET /api/receptionist/doctors`
- `GET /api/receptionist/time-slots/<doctor_id>/<date>`
- `POST /api/receptionist/book-slot`
- `GET /api/receptionist/pending-requests`
- `POST /api/receptionist/approve/<appointment_id>`
- `POST /api/receptionist/reject/<appointment_id>`
- `GET /api/receptionist/suggest-reschedule/<appointment_id>`

### Doctor Endpoints
- `GET /api/doctor/list`
- `GET /api/doctor/queue/<doctor_id>`
- `POST /api/doctor/call-next`
- `POST /api/doctor/override/<appointment_id>`
- `POST /api/doctor/consult-patient/<appointment_id>`
- `POST /api/doctor/consult`
- `GET /api/doctor/patient/<patient_id>/records`

### Pharmacist Endpoints
- `GET /api/pharmacist/medicine/search?q=<term>`
- `GET /api/pharmacist/pending`
- `GET /api/pharmacist/prescription/<presc_id>`
- `GET /api/pharmacist/prescription/<presc_id>/html`
- `POST /api/pharmacist/bill`
- `GET /api/pharmacist/inventory`
- `GET /api/pharmacist/bill/<bill_id>/print`
- `GET /api/pharmacist/dispensing-history`

---

## Deployment Notes

- The app is designed to run against Oracle Database.
- `db_env.bat` is generated during setup with the database credentials used by `run.bat`.
- The project uses Flask development mode by default via `config.DEBUG`.
- For production deployment, update `config.SECRET_KEY`, disable debug mode, and use a proper WSGI server.

---

## Development Workflow

1. Clone or copy the repository.
2. Install Python dependencies with `install_requirements.bat`.
3. Configure and initialize the Oracle database with `setup_db.bat`.
4. Start the application using `run.bat`.
5. Work occurs in:
   - `app/` for request handling and routing
   - `models/` for database access
   - `core_logic/` for workflow algorithms and in-memory structures
   - `templates/` and `static/` for the user interface

---

## Notes

- Login for staff users is based on the staff `name` and password pattern `name123`.
- Patient authentication uses a stored `login_password`.
- The system expects Oracle SQL sequences and tables defined by `hospital_schema.sql`.
- Sample seed data is provided by `insert_sample_data.sql`.
