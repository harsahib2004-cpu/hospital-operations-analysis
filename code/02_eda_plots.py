

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# --- 0. Load and Prepare the Data ---
# This section loads the necessary CSV files and prepares them for analysis.
print("--- Loading and Preparing Data ---")
try:
    # It's assumed you have the 'admissions.csv' and 'billings.csv' files
    # in the same directory as this script.
    admissions_df = pd.read_csv("../data/admissions.csv")
    billings_df = pd.read_csv("../data/billings.csv")
    print("Data loaded successfully.")
except FileNotFoundError as e:
    print(f"Error: {e}. Please ensure all required CSV files are present.")
    exit()

# --- Preprocessing Steps ---

# Convert date columns to the proper datetime format for calculations
admissions_df['AdmissionDate'] = pd.to_datetime(admissions_df['AdmissionDate'])
admissions_df['ActualDischargeDate'] = pd.to_datetime(admissions_df['ActualDischargeDate'])

# Calculate Length of Stay (LOS) in days for each admission
admissions_df['LengthOfStay'] = (admissions_df['ActualDischargeDate'] - admissions_df['AdmissionDate']).dt.days

# Calculate the Readmission Flag (1 for readmission, 0 otherwise)
# First, sort the data to ensure chronological order for each patient
admissions_df = admissions_df.sort_values(by=['PatientID', 'AdmissionDate'])
# Calculate the time since the previous discharge for the same patient
admissions_df['DaysSinceLastDischarge'] = (admissions_df['AdmissionDate'] - admissions_df.groupby('PatientID')['ActualDischargeDate'].shift(1)).dt.days
# Flag as a readmission if it's within 30 days
admissions_df['IsReadmission'] = np.where(admissions_df['DaysSinceLastDischarge'] <= 30, 1, 0)

# Merge admissions with billings to link costs to departments
# A left join ensures we keep all admission records, even if billing data is missing
full_data = pd.merge(admissions_df, billings_df, on='AdmissionID', how='left')

print("Data preprocessing complete.\n")


# --- 1. Analysis: Readmission Rate vs. Length of Stay ---
# This analyzes if the duration of a hospital stay correlates with the readmission rate.
print("--- Generating Plot 1: Readmission Rate vs. Length of Stay ---")

# We will bin the 'LengthOfStay' into categories to make the trend clearer.
bins = [0, 5, 10, 15, 20]
labels = ['1-5 Days', '6-10 Days', '11-15 Days', '16-20 Days']
admissions_df['LengthOfStay_Category'] = pd.cut(admissions_df['LengthOfStay'], bins=bins, labels=labels, right=True)

# Group by the new categories and calculate the average readmission rate
readmission_by_los = admissions_df.groupby('LengthOfStay_Category')['IsReadmission'].mean().reset_index()
readmission_by_los['ReadmissionRate_Percent'] = readmission_by_los['IsReadmission'] * 100

# Visualization
plt.figure(figsize=(12, 7))
sns.set_style("whitegrid")
bar1 = sns.barplot(
    x='LengthOfStay_Category',
    y='ReadmissionRate_Percent',
    data=readmission_by_los,
    palette='YlGnBu'
)
bar1.set_title('Readmission Rate vs. Length of Hospital Stay', fontsize=16, fontweight='bold')
bar1.set_xlabel('Length of Stay (Days)', fontsize=12)
bar1.set_ylabel('Readmission Rate (%)', fontsize=12)
# Add percentage labels on top of each bar for clarity
for index, row in readmission_by_los.iterrows():
    bar1.text(row.name, row.ReadmissionRate_Percent + 0.2, f'{row.ReadmissionRate_Percent:.1f}%', color='black', ha="center")
plt.tight_layout()
plt.savefig("../figures/plot1.png", dpi=150)


# --- 2. Analysis: Treatment Cost per Department ---
print("--- Generating Plot 2: Total Treatment Cost per Department ---")

# Group the merged data by department and sum the costs
cost_by_dept = full_data.groupby('Department')['Cost'].sum().reset_index().sort_values('Cost', ascending=False)

# Visualization
plt.figure(figsize=(10, 7))
sns.set_style("whitegrid")
bar2 = sns.barplot(
    x='Cost',
    y='Department',
    data=cost_by_dept,
    palette='plasma'
)
bar2.set_title('Total Treatment Cost per Department', fontsize=16, fontweight='bold')
bar2.set_xlabel('Total Cost (in millions)', fontsize=12)
bar2.set_ylabel('Department', fontsize=12)
# Format x-axis labels to be more readable (e.g., 10M for 10,000,000)
bar2.set_xticklabels([f'{x/1e6:.1f}M' for x in bar2.get_xticks()])
plt.tight_layout()
plt.savefig("../figures/plot2.png", dpi=150)


# --- 3. Analysis: Length of Stay vs. Recovery Outcome ---
print("--- Generating Plot 3: Length of Stay vs. Recovery Outcome ---")

# A box plot is excellent for showing the distribution of stay lengths for each outcome.
plt.figure(figsize=(10, 6))
sns.set_style("whitegrid")
box1 = sns.boxplot(
    x='Outcome',
    y='LengthOfStay',
    data=admissions_df,
    palette='viridis',
    order=['Recovered', 'Stable', 'Critical'] # Specify a logical order
)
box1.set_title('Distribution of Stay Length by Patient Outcome', fontsize=16, fontweight='bold')
box1.set_xlabel('Patient Outcome', fontsize=12)
box1.set_ylabel('Length of Stay (Days)', fontsize=12)
plt.tight_layout()
plt.savefig("../figures/plot3.png", dpi=150)

print("\nAll EDA plots have been generated.")

