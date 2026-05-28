-- ============================================================
-- Doctor Consulting System — Sample Seed Data
-- Run AFTER hospital_schema.sql:  @insert_sample_data.sql
-- ============================================================

-- Disable substitution variables so & in data is treated as
-- a literal character, not a SQL*Plus prompt trigger.
SET DEFINE OFF

-- ============================================================
-- 1. DEPARTMENT  (3 rows)
-- ============================================================
INSERT INTO DEPARTMENT VALUES ('DEPT001', 'General Medicine',        'Ground Floor');
INSERT INTO DEPARTMENT VALUES ('DEPT002', 'Cardiology & Emergency',  'First Floor');
INSERT INTO DEPARTMENT VALUES ('DEPT003', 'Outpatient Consultation', 'Ground Floor');

-- ============================================================
-- 2. DOCTOR  (4 rows)
-- ============================================================
INSERT INTO DOCTOR VALUES ('DOC001', 'Dr. Rajesh Sharma', 'General Physician', '9876543210', 'LM-45678', 'DEPT001');
INSERT INTO DOCTOR VALUES ('DOC002', 'Dr. Priya Patel',   'Cardiologist',      '9876543211', 'LM-45679', 'DEPT002');
INSERT INTO DOCTOR VALUES ('DOC003', 'Dr. Amit Verma',    'General Surgeon',   '9876543212', 'LM-45680', 'DEPT001');
INSERT INTO DOCTOR VALUES ('DOC004', 'Dr. Meera Nair',    'Pediatrician',      '9876543213', 'LM-45681', 'DEPT003');

-- ============================================================
-- 3. RECEPTIONIST  (1 row)
-- ============================================================
INSERT INTO RECEPTIONIST VALUES ('REC001', 'Receptionist', '9876543200', 'Morning');

-- ============================================================
-- 4. PHARMACIST  (1 row)
-- ============================================================
INSERT INTO PHARMACIST VALUES ('PHA001', 'Pharmacist', '9876543201', 'LN-99999', 'DEPT003');

-- ============================================================
-- 5. PATIENT  (6 rows)
-- ============================================================
INSERT INTO PATIENT VALUES ('PAT001', 'Ramesh Patel', DATE '1985-03-15', 'Male',   'O+',  '9876543601', 'Ahmedabad, Gujarat',  DATE '2025-01-10', 'Ramesh Patel123');
INSERT INTO PATIENT VALUES ('PAT002', 'Sita Sharma',  DATE '1992-07-22', 'Female', 'B-',  '9876543602', 'Surat, Gujarat',      DATE '2026-03-01', 'Sita Sharma123');
INSERT INTO PATIENT VALUES ('PAT003', 'Rahul Verma',  DATE '1978-11-05', 'Male',   'A+',  '9876543603', 'Vadodara, Gujarat',   DATE '2024-11-15', 'Rahul Verma123');
INSERT INTO PATIENT VALUES ('PAT004', 'Meena Rao',    DATE '2001-01-30', 'Female', 'AB+', '9876543604', 'Gandhinagar, Gujarat',DATE '2026-04-01', 'Meena Rao123');
INSERT INTO PATIENT VALUES ('PAT005', 'Arjun Singh',  DATE '1965-09-12', 'Male',   'O-',  '9876543605', 'Rajkot, Gujarat',     DATE '2025-06-20', 'Arjun Singh123');
INSERT INTO PATIENT VALUES ('PAT006', 'Pooja Nair',   DATE '1998-04-18', 'Female', 'B+',  '9876543606', 'Ahmedabad, Gujarat',  DATE '2026-04-05', 'Pooja Nair123');

-- ============================================================
-- 6. APPOINTMENT  (8 rows)
-- priority_level: 1=Critical, 2=Major, 3-5=General grades
-- Queued appointments intentionally have no prescription/bill
-- to reflect real workflow (not yet consulted).
-- ============================================================
-- Completed appointments
INSERT INTO APPOINTMENT VALUES ('APP001', TO_DATE('2026-04-15 09:30:00','YYYY-MM-DD HH24:MI:SS'), 'Completed',       3, 'General',  'Fever and mild cough',       97.5, '120/80',  68.5, 'Online',       'PAT001', 'DOC001', NULL);
INSERT INTO APPOINTMENT VALUES ('APP002', TO_DATE('2026-04-15 10:00:00','YYYY-MM-DD HH24:MI:SS'), 'Completed',       1, 'Critical', 'Severe chest pain',          92.0, '160/100', 75.0, 'Receptionist', 'PAT003', 'DOC002', 'REC001');
INSERT INTO APPOINTMENT VALUES ('APP004', TO_DATE('2026-04-16 14:00:00','YYYY-MM-DD HH24:MI:SS'), 'Completed',       4, 'General',  'Mild headache and fatigue',  96.5, '118/78',  55.0, 'Receptionist', 'PAT002', 'DOC001', 'REC001');
INSERT INTO APPOINTMENT VALUES ('APP005', TO_DATE('2026-04-17 09:00:00','YYYY-MM-DD HH24:MI:SS'), 'Completed',       1, 'Critical', 'Breathing difficulty',       89.0, '145/95',  82.0, 'Receptionist', 'PAT006', 'DOC002', 'REC001');
INSERT INTO APPOINTMENT VALUES ('APP007', TO_DATE('2026-04-18 11:00:00','YYYY-MM-DD HH24:MI:SS'), 'Completed',       2, 'Major',    'High fever with vomiting',   94.5, '135/88',  70.0, 'Receptionist', 'PAT001', 'DOC001', 'REC001');
-- Cancelled appointment (no prescription/bill — patient did not show)
INSERT INTO APPOINTMENT VALUES ('APP008', TO_DATE('2026-04-18 15:45:00','YYYY-MM-DD HH24:MI:SS'), 'Cancelled',       3, 'General',  'Stomach pain',               97.0, '125/82',  58.0, 'Online',       'PAT003', 'DOC003', NULL);
-- Queued appointments (active queue — awaiting consultation)
INSERT INTO APPOINTMENT VALUES ('APP003', TO_DATE('2026-04-19 11:15:00','YYYY-MM-DD HH24:MI:SS'), 'Queued',          2, 'Major',    'Fractured wrist after fall', 98.0, '130/85',  62.0, 'Online',       'PAT005', 'DOC003', NULL);
INSERT INTO APPOINTMENT VALUES ('APP006', TO_DATE('2026-04-19 10:30:00','YYYY-MM-DD HH24:MI:SS'), 'Queued',          5, 'General',  'Routine check-up',           99.0, '110/70',  60.0, 'Online',       'PAT004', 'DOC004', NULL);

-- ============================================================
-- 7. MEDICINE  (8 rows)
-- NOTE: expiry_date uses future dates safe for demo use.
-- ============================================================
INSERT INTO MEDICINE VALUES ('MED001', 'Paracetamol 500mg',  450, 12.50, DATE '2027-12-31', 'PHA001');
INSERT INTO MEDICINE VALUES ('MED002', 'Aspirin 75mg',       280,  8.75, DATE '2027-06-15', 'PHA001');
INSERT INTO MEDICINE VALUES ('MED003', 'Amoxicillin 250mg',  320, 45.00, DATE '2027-10-20', 'PHA001');
INSERT INTO MEDICINE VALUES ('MED004', 'Cetirizine 10mg',    500, 15.00, DATE '2027-03-10', 'PHA001');
INSERT INTO MEDICINE VALUES ('MED005', 'Nebulizer Solution', 120,180.00, DATE '2027-09-05', 'PHA001');
INSERT INTO MEDICINE VALUES ('MED006', 'Ibuprofen 400mg',    350, 22.50, DATE '2027-01-25', 'PHA001');
INSERT INTO MEDICINE VALUES ('MED007', 'ORS Powder',         600, 18.00, DATE '2027-12-15', 'PHA001');
INSERT INTO MEDICINE VALUES ('MED008', 'Calcium Tablet',     400, 35.00, DATE '2027-05-30', 'PHA001');

-- ============================================================
-- 8. PRESCRIPTION  (5 rows — only for Completed appointments)
-- Column: prescription_date  (was 'date' — reserved word, fixed)
-- ============================================================
INSERT INTO PRESCRIPTION VALUES ('PRE001', DATE '2026-04-15', 'PAT001', 'DOC001', 'APP001');
INSERT INTO PRESCRIPTION VALUES ('PRE002', DATE '2026-04-15', 'PAT003', 'DOC002', 'APP002');
INSERT INTO PRESCRIPTION VALUES ('PRE003', DATE '2026-04-16', 'PAT002', 'DOC001', 'APP004');
INSERT INTO PRESCRIPTION VALUES ('PRE004', DATE '2026-04-17', 'PAT006', 'DOC002', 'APP005');
INSERT INTO PRESCRIPTION VALUES ('PRE005', DATE '2026-04-18', 'PAT001', 'DOC001', 'APP007');

-- ============================================================
-- 9. MEDICAL_RECORD  (5 rows — only for Completed appointments)
-- Column: record_date  (was 'date' — reserved word, fixed)
-- ============================================================
INSERT INTO MEDICAL_RECORD VALUES ('MRC001', 'Viral Fever',                        'Rest + Paracetamol',      DATE '2026-04-15', 'PAT001', 'APP001');
INSERT INTO MEDICAL_RECORD VALUES ('MRC002', 'Acute Chest Pain - Suspected Angina','ECG + Aspirin',           DATE '2026-04-15', 'PAT003', 'APP002');
INSERT INTO MEDICAL_RECORD VALUES ('MRC003', 'Tension Headache',                   'Rest + Ibuprofen',        DATE '2026-04-16', 'PAT002', 'APP004');
INSERT INTO MEDICAL_RECORD VALUES ('MRC004', 'Acute Asthma Exacerbation',          'Nebulization + Steroids', DATE '2026-04-17', 'PAT006', 'APP005');
INSERT INTO MEDICAL_RECORD VALUES ('MRC005', 'Gastroenteritis',                    'ORS + Antibiotics',       DATE '2026-04-18', 'PAT001', 'APP007');

-- ============================================================
-- 10. BILL  (5 rows — only for Completed appointments)
-- Column: bill_date  (was 'date' — reserved word, fixed)
-- ============================================================
INSERT INTO BILL VALUES ('BILL001', 1250.00, DATE '2026-04-15', 'PAT001', 'APP001');
INSERT INTO BILL VALUES ('BILL002', 8950.00, DATE '2026-04-15', 'PAT003', 'APP002');
INSERT INTO BILL VALUES ('BILL003',  980.00, DATE '2026-04-16', 'PAT002', 'APP004');
INSERT INTO BILL VALUES ('BILL004', 6750.00, DATE '2026-04-17', 'PAT006', 'APP005');
INSERT INTO BILL VALUES ('BILL005', 1850.00, DATE '2026-04-18', 'PAT001', 'APP007');

-- ============================================================
-- 11. PRESCRIPTION_DETAIL  (8 rows)
-- ============================================================
INSERT INTO PRESCRIPTION_DETAIL VALUES ('PRE001', 'MED001', 15, 'Tablet',    '500mg',    'Twice a day',   5);
INSERT INTO PRESCRIPTION_DETAIL VALUES ('PRE001', 'MED004', 10, 'Tablet',    '10mg',     'Once at night', 5);
INSERT INTO PRESCRIPTION_DETAIL VALUES ('PRE002', 'MED002', 30, 'Tablet',    '75mg',     'Once daily',    7);
INSERT INTO PRESCRIPTION_DETAIL VALUES ('PRE002', 'MED003', 10, 'Tablet',    '250mg',    'Thrice a day',  5);
INSERT INTO PRESCRIPTION_DETAIL VALUES ('PRE003', 'MED006', 20, 'Tablet',    '400mg',    'Twice a day',   7);
INSERT INTO PRESCRIPTION_DETAIL VALUES ('PRE004', 'MED005',  2, 'Liquid',    '5ml',      'As needed',     3);
INSERT INTO PRESCRIPTION_DETAIL VALUES ('PRE004', 'MED008', 15, 'Tablet',    '500mg',    'Once daily',   10);
INSERT INTO PRESCRIPTION_DETAIL VALUES ('PRE005', 'MED007', 10, 'Other',     '1 sachet', 'Thrice a day',  3);

COMMIT;

-- ============================================================
-- VERIFICATION QUERIES — run these to confirm data integrity
-- ============================================================
SELECT 'DEPARTMENT'       AS tbl, COUNT(*) AS cnt FROM DEPARTMENT       UNION ALL
SELECT 'DOCTOR'           AS tbl, COUNT(*) AS cnt FROM DOCTOR           UNION ALL
SELECT 'RECEPTIONIST'     AS tbl, COUNT(*) AS cnt FROM RECEPTIONIST     UNION ALL
SELECT 'PHARMACIST'       AS tbl, COUNT(*) AS cnt FROM PHARMACIST       UNION ALL
SELECT 'PATIENT'          AS tbl, COUNT(*) AS cnt FROM PATIENT          UNION ALL
SELECT 'APPOINTMENT'      AS tbl, COUNT(*) AS cnt FROM APPOINTMENT      UNION ALL
SELECT 'MEDICINE'         AS tbl, COUNT(*) AS cnt FROM MEDICINE         UNION ALL
SELECT 'PRESCRIPTION'     AS tbl, COUNT(*) AS cnt FROM PRESCRIPTION     UNION ALL
SELECT 'MEDICAL_RECORD'   AS tbl, COUNT(*) AS cnt FROM MEDICAL_RECORD   UNION ALL
SELECT 'BILL'             AS tbl, COUNT(*) AS cnt FROM BILL             UNION ALL
SELECT 'PRESCRIPTION_DETAIL' AS tbl, COUNT(*) AS cnt FROM PRESCRIPTION_DETAIL;

EXIT SUCCESS
