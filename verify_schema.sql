-- ============================================================
-- Doctor Consulting System — Schema Verification Script
-- Run in SQL Plus after both schema + seed scripts:
--   @hospital_schema.sql
--   @insert_sample_data.sql
--   @verify_schema.sql
-- ============================================================

PROMPT ============================================================
PROMPT [1] TABLE COUNT — expect 11 tables
PROMPT ============================================================
SELECT COUNT(*) AS table_count
FROM user_tables
WHERE table_name IN (
    'DEPARTMENT','DOCTOR',
    'PATIENT','APPOINTMENT','MEDICINE','PRESCRIPTION',
    'MEDICAL_RECORD','BILL','PRESCRIPTION_DETAIL'
);

PROMPT ============================================================
PROMPT [2] ROW COUNTS PER TABLE
PROMPT Expected: DEPT=3, DOC=4, REC=3, PHA=2, PAT=6,
PROMPT           APPT=8, MED=8, PRESC=5, MEDREC=5, BILL=5, PD=8
PROMPT ============================================================
SELECT 'DEPARTMENT'       AS tbl, COUNT(*) AS cnt FROM DEPARTMENT       UNION ALL
SELECT 'DOCTOR'           AS tbl, COUNT(*) AS cnt FROM DOCTOR           UNION ALL
SELECT 'RECEPTIONIST'     AS tbl, COUNT(*) AS cnt FROM RECEPTIONIST     UNION ALL
SELECT 'PHARMACIST'       AS tbl, COUNT(*) AS cnt FROM PHARMACIST       UNION ALL
SELECT 'PATIENT'          AS tbl, COUNT(*) AS cnt FROM PATIENT          UNION ALL
SELECT 'APPOINTMENT'         AS tbl, COUNT(*) AS cnt FROM APPOINTMENT         UNION ALL
SELECT 'MEDICINE'            AS tbl, COUNT(*) AS cnt FROM MEDICINE            UNION ALL
SELECT 'PRESCRIPTION'        AS tbl, COUNT(*) AS cnt FROM PRESCRIPTION        UNION ALL
SELECT 'MEDICAL_RECORD'      AS tbl, COUNT(*) AS cnt FROM MEDICAL_RECORD      UNION ALL
SELECT 'BILL'                AS tbl, COUNT(*) AS cnt FROM BILL                UNION ALL
SELECT 'PRESCRIPTION_DETAIL' AS tbl, COUNT(*) AS cnt FROM PRESCRIPTION_DETAIL
ORDER BY tbl;

PROMPT ============================================================
PROMPT [3] CONSTRAINT COUNT — expect 22+ constraints
PROMPT ============================================================
SELECT COUNT(*) AS constraint_count
FROM user_constraints
WHERE table_name IN (
    'DEPARTMENT','DOCTOR',
    'PATIENT','APPOINTMENT','MEDICINE','PRESCRIPTION',
    'MEDICAL_RECORD','BILL','PRESCRIPTION_DETAIL'
)
AND constraint_type IN ('P','R','C','U');

PROMPT ============================================================
PROMPT [4] SEQUENCE VERIFICATION — expect 5 sequences
PROMPT ============================================================
SELECT sequence_name, last_number AS next_val
FROM user_sequences
WHERE sequence_name IN (
    'SEQ_PATIENT_ID','SEQ_APPOINTMENT_ID','SEQ_PRESCRIPTION_ID',
    'SEQ_RECORD_ID','SEQ_BILL_ID'
)
ORDER BY sequence_name;

PROMPT ============================================================
PROMPT [5] FOREIGN KEY INTEGRITY — Queued appointments must have
PROMPT     NO prescription, NO medical_record, NO bill
PROMPT     (expect 0 rows for each query below)
PROMPT ============================================================
-- Prescriptions linked to non-Completed appointments
SELECT p.prescription_id, a.status
FROM PRESCRIPTION p
JOIN APPOINTMENT a ON p.appointment_id = a.appointment_id
WHERE a.status NOT IN ('Completed','In-Consultation');

-- Bills linked to non-Completed appointments
SELECT b.bill_id, a.status
FROM BILL b
JOIN APPOINTMENT a ON b.appointment_id = a.appointment_id
WHERE a.status NOT IN ('Completed');

-- Medical records linked to non-Completed appointments
SELECT m.record_id, a.status
FROM MEDICAL_RECORD m
JOIN APPOINTMENT a ON m.appointment_id = a.appointment_id
WHERE a.status NOT IN ('Completed','In-Consultation');

PROMPT ============================================================
PROMPT [6] QUEUE STATE — Active queued appointments
PROMPT     (expect APP003 priority=2, APP006 priority=5)
PROMPT ============================================================
SELECT
    a.appointment_id,
    p.name              AS patient_name,
    d.name              AS doctor_name,
    a.priority_level,
    a.initial_patient_type,
    a.initial_complaint,
    a.vitals_spo2,
    a.vitals_bp,
    a.vitals_weight,
    a.appointment_datetime
FROM APPOINTMENT a
JOIN PATIENT p ON a.patient_id = p.patient_id
JOIN DOCTOR  d ON a.doctor_id  = d.doctor_id
WHERE a.status = 'Queued'
ORDER BY a.priority_level ASC;

PROMPT ============================================================
PROMPT [7] MEDICINE STOCK LEVELS
PROMPT ============================================================
SELECT
    medicine_id,
    medicine_name,
    stock_qty,
    unit_price,
    expiry_date,
    CASE WHEN stock_qty < 50 THEN 'LOW STOCK' ELSE 'OK' END AS stock_status
FROM MEDICINE
ORDER BY stock_qty ASC;

PROMPT ============================================================
PROMPT [8] PRESCRIPTION DETAIL — medicines per prescription
PROMPT ============================================================
SELECT
    pd.prescription_id,
    m.medicine_name,
    pd.quantity,
    pd.dosage_form,
    pd.dosage,
    pd.frequency,
    pd.duration_days
FROM PRESCRIPTION_DETAIL pd
JOIN MEDICINE m ON pd.medicine_id = m.medicine_id
ORDER BY pd.prescription_id, m.medicine_name;

PROMPT ============================================================
PROMPT [9] BILLING SUMMARY
PROMPT ============================================================
SELECT
    b.bill_id,
    p.name          AS patient_name,
    b.total_amount,
    b.bill_date,
    a.status        AS appt_status
FROM BILL b
JOIN PATIENT     p ON b.patient_id     = p.patient_id
JOIN APPOINTMENT a ON b.appointment_id = a.appointment_id
ORDER BY b.bill_date;

PROMPT ============================================================
PROMPT [10] DOCTOR WORKLOAD — appointments per doctor
PROMPT ============================================================
SELECT
    d.doctor_id,
    d.name          AS doctor_name,
    d.specialization,
    COUNT(a.appointment_id)                                          AS total_appointments,
    SUM(CASE WHEN a.status = 'Queued'          THEN 1 ELSE 0 END)   AS queued,
    SUM(CASE WHEN a.status = 'In-Consultation' THEN 1 ELSE 0 END)   AS in_consultation,
    SUM(CASE WHEN a.status = 'Completed'       THEN 1 ELSE 0 END)   AS completed
FROM DOCTOR d
LEFT JOIN APPOINTMENT a ON d.doctor_id = a.doctor_id
GROUP BY d.doctor_id, d.name, d.specialization
ORDER BY d.doctor_id;

PROMPT ============================================================
PROMPT VERIFICATION COMPLETE
PROMPT ============================================================
