import pandas as pd
from faker import Faker
import random
from datetime import datetime, timedelta
import numpy as np

# Initialize Faker for generating synthetic data
fake = Faker('en_IN')

# --- CONFIGURATION ---
NUM_PATIENTS = 100000
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2023, 12, 31)  # Full year for seasonality
AB_TEST_PATIENT_COUNT = 1000  # Number of patients to include in the A/B test
DISCHARGE_DELAY_RATE = 0.15  # 15% of admissions will have a delay

print("--- Starting Hyper-Realistic Data Generation ---")
print(f"Generating data for {NUM_PATIENTS} patients with 6 interconnected tables.")

# --- REALISTIC DATA CATALOGS ---

TREATMENT_CATALOG = {
    'Cardiology': {
        'Hypertension': {'treatments': ['Medication Management', 'Echocardiogram'], 'age_range': (40, 90),
                         'readmission_risk': 0.25, 'is_diabetic_related': True},
        'Coronary Artery Disease': {'treatments': ['Angioplasty', 'Bypass Surgery'], 'age_range': (50, 90),
                                    'readmission_risk': 0.35, 'is_diabetic_related': True},
        'Heart Failure': {'treatments': ['Medication Management', 'Echocardiogram'], 'age_range': (60, 90),
                          'readmission_risk': 0.45, 'is_diabetic_related': True},
    },
    'Oncology': {
        'Breast Cancer': {'treatments': ['Chemotherapy Session', 'Radiation Therapy', 'Biopsy'], 'age_range': (40, 80),
                          'readmission_risk': 0.40},
        'Lung Cancer': {'treatments': ['Chemotherapy Session', 'Radiation Therapy', 'Biopsy'], 'age_range': (50, 90),
                        'readmission_risk': 0.45},
    },
    'Orthopedics': {
        'Fracture': {'treatments': ['Physical Therapy'], 'age_range': (10, 90), 'readmission_risk': 0.10},
        'Osteoarthritis': {'treatments': ['Knee Replacement', 'Hip Replacement'], 'age_range': (55, 90),
                           'readmission_risk': 0.15},
    },
    'Neurology': {
        'Stroke': {'treatments': ['Thrombolytic Therapy', 'MRI Scan'], 'age_range': (50, 90), 'readmission_risk': 0.35},
        'Epilepsy': {'treatments': ['Medication Management', 'EEG'], 'age_range': (10, 90), 'readmission_risk': 0.20},
    },
    'General Surgery': {
        'Appendicitis': {'treatments': ['Appendectomy'], 'age_range': (10, 40), 'readmission_risk': 0.05},
        'Gallstones': {'treatments': ['Cholecystectomy'], 'age_range': (40, 80), 'readmission_risk': 0.12},
    }
}

TREATMENT_COSTS = {
    'Angioplasty': 100000, 'Bypass Surgery': 250000, 'Echocardiogram': 3500,
    'Medication Management': 1000, 'Chemotherapy Session': 50000, 'Radiation Therapy': 80000,
    'Biopsy': 10000, 'Knee Replacement': 180000, 'Hip Replacement': 220000,
    'Physical Therapy': 1500, 'MRI Scan': 8000, 'EEG': 4000,
    'Thrombolytic Therapy': 70000, 'Appendectomy': 50000, 'Cholecystectomy': 60000
}

BED_CATALOG = {
    'Cardiology': list(range(101, 151)), 'Oncology': list(range(201, 241)),
    'Orthopedics': list(range(301, 341)), 'Neurology': list(range(401, 441)),
    'General Surgery': list(range(501, 531))
}
bed_schedule = {bed: [] for dept_beds in BED_CATALOG.values() for bed in dept_beds}


def is_bed_available(bed_number, start, end):
    for booking in bed_schedule[bed_number]:
        if not (end < booking['start'] or start > booking['end']):
            return False
    return True


def book_bed(bed_number, start, end):
    bed_schedule[bed_number].append({'start': start, 'end': end})


# --- 1. GENERATE PATIENTS TABLE ---
print("Generating Patients data...")
patients_data = [{'PatientID': 1001 + i, 'FirstName': fake.first_name(), 'LastName': fake.last_name(),
                  'DateOfBirth': fake.date_of_birth(minimum_age=10, maximum_age=90),
                  'Gender': random.choice(['Male', 'Female', 'Other']), 'Address': fake.address().replace('\n', ', '),
                  'PhoneNumber': fake.phone_number()} for i in range(NUM_PATIENTS)]
patients_df = pd.DataFrame(patients_data)

# --- 2. GENERATE ADMISSIONS AND LINKED TABLES ---
print("Generating interconnected data for all tables...")
admissions_data, treatments_data, billings_data, ab_test_data, discharge_delays_data = [], [], [], [], []
admission_id_counter, treatment_id_counter, billing_id_counter = 5001, 20001, 70001
ab_test_participants = set()


def get_seasonal_admission_date():
    month = \
    random.choices(population=range(1, 13), weights=[1.2, 1.1, 0.8, 0.7, 0.8, 1.0, 1.1, 1.1, 0.9, 0.8, 1.0, 1.2], k=1)[
        0]
    day = random.randint(1, 28)
    return datetime(2023, month, day, random.randint(0, 23), random.randint(0, 59))


admission_queue = [(patient, None) for patient in patients_df.itertuples()]

while admission_queue:
    if not admission_queue: break
    patient, last_discharge_date = admission_queue.pop(0)

    is_initial_admission = last_discharge_date is None
    admission_date = get_seasonal_admission_date() if is_initial_admission else last_discharge_date + timedelta(
        days=random.randint(3, 30))
    if admission_date > END_DATE: continue

    patient_age = (admission_date.date() - patient.DateOfBirth).days / 365.25
    possible_diagnoses = [(dept, diag, details) for dept, diags in TREATMENT_CATALOG.items() for diag, details in
                          diags.items() if details['age_range'][0] <= patient_age <= details['age_range'][1]]
    if not possible_diagnoses: continue

    department, primary_diagnosis, diag_details = random.choice(possible_diagnoses)

    outcome_weights = [0.7, 0.2, 0.1] if is_initial_admission else [0.5, 0.3, 0.2]
    outcome = random.choices(['Recovered', 'Stable', 'Critical'], weights=outcome_weights, k=1)[0]

    # Skewed Length of Stay
    if outcome == 'Recovered':
        length_of_stay = int(np.random.lognormal(mean=1.5, sigma=0.4)) + 1
    elif outcome == 'Stable':
        length_of_stay = int(np.random.lognormal(mean=2.2, sigma=0.5)) + 3
    else:
        length_of_stay = int(np.random.lognormal(mean=2.8, sigma=0.6)) + 5

    planned_discharge_date = admission_date + timedelta(days=length_of_stay)

    # Discharge Delays
    actual_discharge_date = planned_discharge_date
    if random.random() < DISCHARGE_DELAY_RATE:
        delay_hours = random.randint(2, 24)
        actual_discharge_date += timedelta(hours=delay_hours)
        delay_reason = random.choice(
            ['Awaiting Specialist Consultation', 'Pharmacy Delay', 'Awaiting Lab Results', 'Family Arrangement'])
        discharge_delays_data.append(
            {'AdmissionID': admission_id_counter, 'DelayReason': delay_reason, 'DelayHours': delay_hours})

    available_beds = [b for b in BED_CATALOG[department] if is_bed_available(b, admission_date, actual_discharge_date)]
    if not available_beds: continue
    bed_number = random.choice(available_beds)
    book_bed(bed_number, admission_date, actual_discharge_date)

    admission_id = admission_id_counter
    admissions_data.append(
        {'AdmissionID': admission_id, 'PatientID': patient.PatientID, 'AdmissionDate': admission_date,
         'PlannedDischargeDate': planned_discharge_date, 'ActualDischargeDate': actual_discharge_date,
         'Department': department, 'BedNumber': bed_number, 'PrimaryDiagnosis': primary_diagnosis, 'Outcome': outcome})
    admission_id_counter += 1

    for treatment_name in diag_details['treatments']:
        base_cost = TREATMENT_COSTS[treatment_name]
        cost_multiplier = 1.0 if outcome == 'Recovered' else (1.2 if outcome == 'Stable' else 1.5)
        # Skewed Cost
        cost = round(np.random.lognormal(mean=np.log(base_cost), sigma=0.2) * cost_multiplier, 2)

        treatments_data.append(
            {'TreatmentID': treatment_id_counter, 'AdmissionID': admission_id, 'TreatmentName': treatment_name,
             'TreatmentDate': admission_date + timedelta(days=random.randint(1, max(1, length_of_stay - 1)))})
        billings_data.append(
            {'BillingID': billing_id_counter, 'AdmissionID': admission_id, 'TreatmentID': treatment_id_counter,
             'Cost': cost, 'BillingDate': actual_discharge_date,
             'PaymentStatus': random.choices(['Paid', 'Unpaid', 'Insurance Claim'], weights=[0.75, 0.15, 0.10], k=1)[
                 0]})
        treatment_id_counter += 1
        billing_id_counter += 1

    # A/B Test Enrollment for Diabetic-Related Conditions
    if diag_details.get('is_diabetic_related') and len(
            ab_test_participants) < AB_TEST_PATIENT_COUNT and patient.PatientID not in ab_test_participants:
        ab_test_participants.add(patient.PatientID)
        plan_name = 'Plan A' if random.random() < 0.5 else 'Plan B'
        readmitted_ab = 1 if random.random() < (0.25 if plan_name == 'Plan A' else 0.13) else 0
        ab_test_data.append({'PatientID': patient.PatientID, 'AdmissionID': admission_id, 'TreatmentPlan': plan_name,
                             'Readmitted': readmitted_ab})

    if random.random() < diag_details['readmission_risk']:
        admission_queue.append((patient, actual_discharge_date))

# --- Convert to DataFrames and Save ---
patients_df = pd.DataFrame(patients_data)
admissions_df = pd.DataFrame(admissions_data)
treatments_df = pd.DataFrame(treatments_data)
billings_df = pd.DataFrame(billings_data)
ab_test_df = pd.DataFrame(ab_test_data)
discharge_delays_df = pd.DataFrame(discharge_delays_data)

# --- SAVE TO SIX SEPARATE CSV FILES ---
print("\nSaving data to six separate CSV files...")
patients_df.to_csv('patients.csv', index=False)
admissions_df.to_csv('admissions.csv', index=False)
treatments_df.to_csv('treatments.csv', index=False)
billings_df.to_csv('billings.csv', index=False)
ab_test_df.to_csv('ab_test_data.csv', index=False)
discharge_delays_df.to_csv('discharge_delays.csv', index=False)

print("\n--- DATA GENERATION COMPLETE ---")
print(f"Generated {len(patients_df)} Patients.")
print(f"Generated {len(admissions_df)} Admissions.")
print(f"Generated {len(treatments_df)} Treatments.")
print(f"Generated {len(billings_df)} Billing records.")
print(f"Generated {len(ab_test_df)} A/B test records.")
print(f"Generated {len(discharge_delays_df)} discharge delay records.")
print(
    "\nFiles created: patients.csv, admissions.csv, treatments.csv, billings.csv, ab_test_data.csv, discharge_delays.csv")
