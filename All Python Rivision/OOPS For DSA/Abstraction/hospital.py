from abc import ABC, abstractmethod


class Person(ABC):

    def __init__(self, name, age, contact_number):
        self.name = name
        self.age = age
        self._contact_number = contact_number

    @abstractmethod
    def display_details(self):
        pass


class Patient(Person):
    patient_count = 0

    def __init__(self, name, age, contact_number, patient_id, disease):
        super().__init__(name, age, contact_number)

        self.patient_id = patient_id
        self.disease = disease
        self.doctor_assign = None

    def display_details(self):
        print(f"Patient Name: {self.name}")
        print(f"Patient Age: {self.age}")
        print(f"Patient Contact Number: {self._contact_number}")
        print(f"Patient ID: {self.patient_id}")
        print(f"Patient Disease: {self.disease}")
        print(f"Doctor Assigned: {self.doctor_assign}")


class Doctor(Person):
    doctor_count = 0

    def __init__(
        self,
        name,
        age,
        contact_number,
        doctor_id,
        specialization,
        consult_fees
    ):
        super().__init__(name, age, contact_number)

        self.doctor_id = doctor_id
        self.specialization = specialization
        self.consult_fees = consult_fees

    def display_details(self):
        print(f"Doctor Name: {self.name}")
        print(f"Doctor Age: {self.age}")
        print(f"Doctor Contact Number: {self._contact_number}")
        print(f"Doctor ID: {self.doctor_id}")
        print(f"Doctor Specialization: {self.specialization}")
        print(f"Doctor Consultation Fees: {self.consult_fees}")


class Staff(Person):
    staff_count = 0

    def __init__(
        self,
        name,
        age,
        contact_number,
        staff_id,
        department,
        salary
    ):
        super().__init__(name, age, contact_number)

        self.staff_id = staff_id
        self.department = department
        self.salary = salary

    def display_details(self):
        print(f"Staff Name: {self.name}")
        print(f"Staff Age: {self.age}")
        print(f"Staff Contact Number: {self._contact_number}")
        print(f"Staff ID: {self.staff_id}")
        print(f"Staff Department: {self.department}")
        print(f"Staff Salary: {self.salary}")


class Hospital:

    def __init__(self):
        self.patients = []
        self.doctors = []
        self.staff_members = []

    def add_patient(self, patient):
        self.patients.append(patient)
        Patient.patient_count += 1

        print(
            f"Patient Added Successfully. "
            f"Total Patients: {Patient.patient_count}"
        )

    def add_doctor(self, doctor):
        self.doctors.append(doctor)
        Doctor.doctor_count += 1

        print(
            f"Doctor Added Successfully. "
            f"Total Doctors: {Doctor.doctor_count}"
        )

    def add_staff(self, staff_member):
        self.staff_members.append(staff_member)
        Staff.staff_count += 1

        print(
            f"Staff Added Successfully. "
            f"Total Staff: {Staff.staff_count}"
        )

    def display_patient(self, patient):
        patient.display_details()

    def display_doctor(self, doctor):
        doctor.display_details()

    def display_staff(self, staff_member):
        staff_member.display_details()

    def search_patient(self, patient_id):

        for patient in self.patients:

            if patient.patient_id == patient_id:
                print("\nPatient Found:")
                patient.display_details()
                return

        print("Patient Not Found.")

    def assign_doctor_to_patient(self, patient, doctor):

        patient.doctor_assign = doctor.name

        print(
            f"Doctor {doctor.name} assigned "
            f"to Patient {patient.name}"
        )


# -------------------------------
# Patient
# -------------------------------

name = input("Enter Patient Name: ")
age = int(input("Enter Patient Age: "))
contact_number = input("Enter Patient Contact Number: ")
patient_id = input("Enter Patient ID: ")
disease = input("Enter Patient Disease: ")

patient = Patient(
    name,
    age,
    contact_number,
    patient_id,
    disease
)


# -------------------------------
# Doctor
# -------------------------------

doctor_name = input("\nEnter Doctor Name: ")
doctor_age = int(input("Enter Doctor Age: "))
doctor_contact_number = input("Enter Doctor Contact Number: ")
doctor_id = input("Enter Doctor ID: ")
specialization = input("Enter Doctor Specialization: ")
consult_fees = float(input("Enter Doctor Consult Fees: "))

doctor = Doctor(
    doctor_name,
    doctor_age,
    doctor_contact_number,
    doctor_id,
    specialization,
    consult_fees
)


# -------------------------------
# Staff
# -------------------------------

staff_name = input("\nEnter Staff Name: ")
staff_age = int(input("Enter Staff Age: "))
staff_contact_number = input("Enter Staff Contact Number: ")
staff_id = input("Enter Staff ID: ")
department = input("Enter Staff Department: ")
salary = float(input("Enter Staff Salary: "))

staff_member = Staff(
    staff_name,
    staff_age,
    staff_contact_number,
    staff_id,
    department,
    salary
)


# -------------------------------
# Hospital
# -------------------------------

hospital = Hospital()

hospital.add_patient(patient)
hospital.add_doctor(doctor)
hospital.add_staff(staff_member)


# -------------------------------
# Display Details
# -------------------------------

print("\n--- Patient Details ---")
hospital.display_patient(patient)

print("\n--- Doctor Details ---")
hospital.display_doctor(doctor)

print("\n--- Staff Details ---")
hospital.display_staff(staff_member)


# -------------------------------
# Search Patient
# -------------------------------

print("\n--- Search Patient ---")
search_id = input("Enter Patient ID to Search: ")

hospital.search_patient(search_id)


# -------------------------------
# Assign Doctor
# -------------------------------

print("\n--- Assign Doctor ---")

hospital.assign_doctor_to_patient(
    patient,
    doctor
)


# Display Updated Patient

print("\n--- Updated Patient Details ---")
hospital.display_patient(patient)