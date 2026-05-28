-- ============================================================
-- Doctor Consulting System — Oracle Schema
-- Run in SQL Plus as: @hospital_schema.sql
-- ============================================================

-- ============================================================
-- SECTION 0: Clean drop (reverse FK order)
-- ============================================================
BEGIN EXECUTE IMMEDIATE 'DROP TABLE PRESCRIPTION_DETAIL CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE BILL              CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE MEDICAL_RECORD    CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE PRESCRIPTION      CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE APPOINTMENT       CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE MEDICINE          CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE PATIENT           CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/


BEGIN EXECUTE IMMEDIATE 'DROP TABLE DOCTOR            CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE PHARMACIST        CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE RECEPTIONIST      CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE DEPARTMENT        CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/

-- ============================================================
-- TABLE 1: DEPARTMENT
-- ============================================================
CREATE TABLE DEPARTMENT (
    dept_id   VARCHAR2(10)  PRIMARY KEY,
    dept_name VARCHAR2(50)  NOT NULL,
    location  VARCHAR2(100) NOT NULL
);

-- ============================================================
-- TABLE 2: DOCTOR
-- ============================================================
CREATE TABLE DOCTOR (
    doctor_id      VARCHAR2(10)  PRIMARY KEY,
    name           VARCHAR2(100) NOT NULL,
    specialization VARCHAR2(50)  NOT NULL,
    phone          VARCHAR2(15)  NOT NULL,
    license_no     VARCHAR2(20)  NOT NULL UNIQUE,
    dept_id        VARCHAR2(10)  NOT NULL,
    CONSTRAINT fk_doctor_dept FOREIGN KEY (dept_id) REFERENCES DEPARTMENT(dept_id)
);


-- ============================================================
-- TABLE 3: RECEPTIONIST
-- ============================================================
CREATE TABLE RECEPTIONIST (
    receptionist_id VARCHAR2(10)  PRIMARY KEY,
    name            VARCHAR2(100) NOT NULL,
    phone           VARCHAR2(15)  NOT NULL,
    shift           VARCHAR2(20)  NOT NULL,
    CONSTRAINT chk_receptionist_shift CHECK (shift IN ('Morning','Evening','Night'))
);

-- ============================================================
-- TABLE 4: PHARMACIST
-- ============================================================
CREATE TABLE PHARMACIST (
    pharmacist_id VARCHAR2(10)  PRIMARY KEY,
    name          VARCHAR2(100) NOT NULL,
    phone         VARCHAR2(15)  NOT NULL,
    license_no    VARCHAR2(20)  NOT NULL UNIQUE,
    dept_id       VARCHAR2(10)  NOT NULL,
    CONSTRAINT fk_pharmacist_dept FOREIGN KEY (dept_id) REFERENCES DEPARTMENT(dept_id)
);

-- ============================================================
-- TABLE 5: PATIENT
-- ============================================================
CREATE TABLE PATIENT (
    patient_id        VARCHAR2(10)  PRIMARY KEY,
    name              VARCHAR2(100) NOT NULL,
    dob               DATE          NOT NULL,
    gender            VARCHAR2(10)  NOT NULL,
    blood_group       VARCHAR2(5)   NOT NULL,
    phone             VARCHAR2(15)  NOT NULL,
    address           VARCHAR2(200) NOT NULL,
    registration_date DATE          NOT NULL,
    login_password    VARCHAR2(100) NOT NULL,
    CONSTRAINT chk_patient_gender     CHECK (gender     IN ('Male','Female','Other')),
    CONSTRAINT chk_patient_bloodgroup CHECK (blood_group IN ('A+','A-','B+','B-','AB+','AB-','O+','O-'))
);

-- ============================================================
-- TABLE 6: APPOINTMENT
-- NOTE: priority_level 1=Critical, 2=Major, 3-5=General grades
-- ============================================================
CREATE TABLE APPOINTMENT (
    appointment_id       VARCHAR2(10)  PRIMARY KEY,
    appointment_datetime DATE          NOT NULL,
    status               VARCHAR2(20)  NOT NULL,
    priority_level       NUMBER(1)     NOT NULL,
    initial_patient_type VARCHAR2(10)  NOT NULL,
    initial_complaint    VARCHAR2(500),
    vitals_spo2          NUMBER(5,2),
    vitals_bp            VARCHAR2(20),
    vitals_weight        NUMBER(5,2),
    booked_by            VARCHAR2(15)  NOT NULL,
    patient_id           VARCHAR2(10)  NOT NULL,
    doctor_id            VARCHAR2(10)  NOT NULL,
    receptionist_id      VARCHAR2(10),
    CONSTRAINT chk_appt_status       CHECK (status               IN ('Pending','Queued','In-Consultation','Completed','Cancelled','No-Show')),
    CONSTRAINT chk_appt_priority     CHECK (priority_level       BETWEEN 1 AND 5),
    CONSTRAINT chk_appt_pattype      CHECK (initial_patient_type IN ('General','Major','Critical')),
    CONSTRAINT chk_appt_bookedby     CHECK (booked_by            IN ('Online','Receptionist')),
    CONSTRAINT fk_appt_patient       FOREIGN KEY (patient_id)       REFERENCES PATIENT(patient_id),
    CONSTRAINT fk_appt_doctor        FOREIGN KEY (doctor_id)        REFERENCES DOCTOR(doctor_id),
    CONSTRAINT fk_appt_receptionist  FOREIGN KEY (receptionist_id)  REFERENCES RECEPTIONIST(receptionist_id)
);

-- ============================================================
-- TABLE 7: MEDICINE
-- NOTE: expiry_date CHECK against SYSDATE removed — Oracle
--       evaluates CHECK constraints at DML time which causes
--       issues with static seed data. Expiry validation is
--       enforced in the application layer (models/medicine.py).
-- ============================================================
CREATE TABLE MEDICINE (
    medicine_id   VARCHAR2(10)  PRIMARY KEY,
    medicine_name VARCHAR2(100) NOT NULL,
    stock_qty     NUMBER(6)     NOT NULL,
    unit_price    NUMBER(8,2)   NOT NULL,
    expiry_date   DATE          NOT NULL,
    pharmacist_id VARCHAR2(10),
    CONSTRAINT chk_medicine_stock CHECK (stock_qty  >= 0),
    CONSTRAINT chk_medicine_price CHECK (unit_price >= 0),
    CONSTRAINT fk_medicine_pharmacist FOREIGN KEY (pharmacist_id) REFERENCES PHARMACIST(pharmacist_id)
);

-- ============================================================
-- TABLE 8: PRESCRIPTION
-- NOTE: Column renamed from 'date' (reserved word) to
--       'prescription_date' to avoid Oracle parser errors.
-- ============================================================
CREATE TABLE PRESCRIPTION (
    prescription_id   VARCHAR2(10) PRIMARY KEY,
    prescription_date DATE         NOT NULL,
    patient_id        VARCHAR2(10) NOT NULL,
    doctor_id         VARCHAR2(10) NOT NULL,
    appointment_id    VARCHAR2(10),
    CONSTRAINT fk_presc_patient     FOREIGN KEY (patient_id)    REFERENCES PATIENT(patient_id),
    CONSTRAINT fk_presc_doctor      FOREIGN KEY (doctor_id)     REFERENCES DOCTOR(doctor_id),
    CONSTRAINT fk_presc_appointment FOREIGN KEY (appointment_id) REFERENCES APPOINTMENT(appointment_id)
);

-- ============================================================
-- TABLE 9: MEDICAL_RECORD
-- NOTE: Column renamed from 'date' to 'record_date'.
-- ============================================================
CREATE TABLE MEDICAL_RECORD (
    record_id      VARCHAR2(10)  PRIMARY KEY,
    diagnosis      VARCHAR2(255) NOT NULL,
    treatment      VARCHAR2(500) NOT NULL,
    record_date    DATE          NOT NULL,
    patient_id     VARCHAR2(10)  NOT NULL,
    appointment_id VARCHAR2(10),
    CONSTRAINT fk_medrec_patient     FOREIGN KEY (patient_id)    REFERENCES PATIENT(patient_id),
    CONSTRAINT fk_medrec_appointment FOREIGN KEY (appointment_id) REFERENCES APPOINTMENT(appointment_id)
);

-- ============================================================
-- TABLE 10: BILL
-- NOTE: Column renamed from 'date' to 'bill_date'.
-- ============================================================
CREATE TABLE BILL (
    bill_id        VARCHAR2(10)  PRIMARY KEY,
    total_amount   NUMBER(10,2)  NOT NULL,
    bill_date      DATE          NOT NULL,
    patient_id     VARCHAR2(10)  NOT NULL,
    appointment_id VARCHAR2(10),
    CONSTRAINT chk_bill_amount      CHECK (total_amount >= 0),
    CONSTRAINT fk_bill_patient      FOREIGN KEY (patient_id)    REFERENCES PATIENT(patient_id),
    CONSTRAINT fk_bill_appointment  FOREIGN KEY (appointment_id) REFERENCES APPOINTMENT(appointment_id)
);

-- ============================================================
-- TABLE 11: PRESCRIPTION_DETAIL  (Composite PK — Weak Entity)
-- ============================================================
CREATE TABLE PRESCRIPTION_DETAIL (
    prescription_id VARCHAR2(10) NOT NULL,
    medicine_id     VARCHAR2(10) NOT NULL,
    quantity        NUMBER(5)    NOT NULL,
    dosage_form     VARCHAR2(15) NOT NULL,
    dosage          VARCHAR2(100) NOT NULL,
    frequency       VARCHAR2(100) NOT NULL,
    duration_days   NUMBER(3)    NOT NULL,
    CONSTRAINT pk_presc_detail    PRIMARY KEY (prescription_id, medicine_id),
    CONSTRAINT chk_pd_quantity    CHECK (quantity      >= 1),
    CONSTRAINT chk_pd_dosageform  CHECK (dosage_form   IN ('Tablet','Liquid','Injection','Other')),
    CONSTRAINT chk_pd_duration    CHECK (duration_days >= 1),
    CONSTRAINT fk_pd_prescription FOREIGN KEY (prescription_id) REFERENCES PRESCRIPTION(prescription_id),
    CONSTRAINT fk_pd_medicine     FOREIGN KEY (medicine_id)     REFERENCES MEDICINE(medicine_id)
);

-- ============================================================
-- SECTION: Sequences for auto-generating PKs at runtime
-- ============================================================
BEGIN EXECUTE IMMEDIATE 'DROP SEQUENCE seq_patient_id';      EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP SEQUENCE seq_appointment_id';  EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP SEQUENCE seq_prescription_id'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP SEQUENCE seq_record_id';       EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP SEQUENCE seq_bill_id';         EXCEPTION WHEN OTHERS THEN NULL; END;
/

-- Patient IDs: PAT001 … PAT999
CREATE SEQUENCE seq_patient_id
    START WITH 7
    INCREMENT BY 1
    NOCACHE
    NOCYCLE;

-- Appointment IDs: APP001 … APP999
CREATE SEQUENCE seq_appointment_id
    START WITH 9
    INCREMENT BY 1
    NOCACHE
    NOCYCLE;

-- Prescription IDs: PRE001 … PRE999
CREATE SEQUENCE seq_prescription_id
    START WITH 6
    INCREMENT BY 1
    NOCACHE
    NOCYCLE;

-- Medical Record IDs: MRC001 … MRC999
CREATE SEQUENCE seq_record_id
    START WITH 6
    INCREMENT BY 1
    NOCACHE
    NOCYCLE;

-- Bill IDs: BILL001 … BILL999
CREATE SEQUENCE seq_bill_id
    START WITH 6
    INCREMENT BY 1
    NOCACHE
    NOCYCLE;

COMMIT;

-- ============================================================
-- VERIFICATION
-- ============================================================
SELECT table_name FROM user_tables
WHERE table_name IN (
    'DEPARTMENT','DOCTOR','RECEPTIONIST','PHARMACIST',
    'PATIENT','APPOINTMENT','MEDICINE','PRESCRIPTION',
    'MEDICAL_RECORD','BILL','PRESCRIPTION_DETAIL'
)
ORDER BY table_name;

EXIT SUCCESS
