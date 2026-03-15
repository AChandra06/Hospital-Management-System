from django.shortcuts import render, redirect
from .models import Doctor, Patient, Appointment
from .forms import DoctorForm, PatientForm, AppointmentForm
from .models import Billing
from .forms import BillingForm
from django.db.models import Sum
from .forms import DoctorForm
from .forms import PatientForm
from django.shortcuts import get_object_or_404
from datetime import timedelta
from datetime import time
from django.utils.timezone import make_aware
from django.http import HttpResponse
from datetime import time
from .models import Doctor, Appointment

SPECIALIZATION_MAP = {
    "heart": "Cardiologist",
    "chest": "Cardiologist",
    "breathing": "Cardiologist",
    "skin": "Dermatologist",
    "rash": "Dermatologist",
    "child": "Pediatrician",
    "knee": "Orthopedic",
    "bone": "Orthopedic",
    "fracture": "Orthopedic",
    "pregnancy": "Gynecologist",
    "brain": "Neurologist",
    "ear": "ENT",
    "eye": "Ophthalmologist",
    "stress": "Psychiatrist",
    "fever": "General Physician",
    "stomach issue": "General Physician",
    "teeth": "Dentist",
    "botox and fillers": "plastic surgeon"
}

def find_available_doctors(problem, date, t):
    problem = problem.lower()

    specialization = None
    for keyword, spec in SPECIALIZATION_MAP.items():
        if keyword in problem:
            specialization = spec
            break

    if not specialization:
        return []

    doctors = Doctor.objects.filter(
        specialization__icontains=specialization
    )

    available_doctors = []

    for doctor in doctors:
        if doctor.start_time <= t <= doctor.end_time:
            conflict = Appointment.objects.filter(
                doctor=doctor,
                date=date,
                time=t
            ).exists()

            if not conflict:
                available_doctors.append(doctor)

    return available_doctors

def assign_doctor(problem, requested_dt):

    problem = problem.lower()

    specialization = None
    for keyword, spec in SPECIALIZATION_MAP.items():
        if keyword in problem:
            specialization = spec
            break

    if not specialization:
        return None, None

    doctors = Doctor.objects.filter(
        specialization__icontains=specialization
    ).order_by("id")

    for doctor in doctors:

        # check working hours
        if not (doctor.start_time <= requested_dt.time() <= doctor.end_time):
            continue

        # if slot free → assign immediately
        exists = Appointment.objects.filter(
            doctor=doctor,
            appointment_datetime=requested_dt
        ).exists()

        if not exists:
            return doctor, requested_dt

        # otherwise find next free slot
        next_time = requested_dt

        while next_time.time() <= doctor.end_time:

            next_time += timedelta(minutes=30)

            if not Appointment.objects.filter(
                doctor=doctor,
                appointment_datetime=next_time
            ).exists():
                return doctor, next_time

    return None, None

def home(request):
    return render(request, "home.html")


def doctors(request):
    return render(request, "doctors.html", {"doctors": Doctor.objects.all()})


def add_doctor(request):
    form = DoctorForm(request.POST or None)

    if form.is_valid():
        form.save()
        return redirect("doctors")

    return render(request, "form.html", {"form": form, "title": "Add Doctor"})


def patients(request):
    return render(request, "patients.html", {"patients": Patient.objects.all()})


def add_patient(request):
    form = PatientForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("patients")
    return render(request, "form.html", {"form": form, "title": "Add Patient"})


def appointments(request):
    appointments = Appointment.objects.select_related(
    "patient", "doctor"
    ).all().order_by("-appointment_datetime")

    return render(request, "appointments.html", {
        "appointments": appointments
    })


def add_appointment(request):

    form = AppointmentForm(request.POST or None)

    if form.is_valid():

        appointment = form.save(commit=False)

        patient = appointment.patient
        requested_time = appointment.appointment_datetime
        problem = patient.problem

        doctor, slot = assign_doctor(problem, requested_time)

        if not doctor:
            form.add_error(None, "No doctor available for this problem")
            return render(request, "form.html", {"form": form})

        appointment.doctor = doctor
        appointment.appointment_datetime = slot
        appointment.save()
        if not hasattr(appointment, "bill"):
            doctor = appointment.doctor
            ptype = appointment.patient.patient_type.lower()

            fee = doctor.emergency_fee if ptype == "emergency" else doctor.normal_fee

            bill = Billing.objects.filter(appointment=appointment).first()

            if not bill:
                Billing.objects.create(
                appointment=appointment,
                total_fee=fee
            )
            elif bill.total_fee is None:
                bill.total_fee = fee
                bill.save()

        doctor = appointment.doctor
        ptype = appointment.patient.patient_type.lower()

        fee = doctor.emergency_fee if ptype == "emergency" else doctor.normal_fee

        Billing.objects.get_or_create(
            appointment=appointment,
            defaults={"total_fee": fee}
        )

        if ptype == "emergency":
            fee = doctor.emergency_fee
        else:
            fee = doctor.normal_fee

        Billing.objects.create(
        appointment=appointment,
        total_fee=fee
        )
        return redirect("receipt", appointment.id)
    return render(request, "form.html", {"form": form, "title": "Book Appointment"})

def billing_list(request):
    bills = Billing.objects.select_related(
        "appointment__patient",
        "appointment__doctor"
    ).all().order_by("-id")

    return render(request, "billing_list.html", {"bills": bills})


def add_bill(request):
    form = BillingForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("billing")
    return render(request, "form.html", {"form": form, "title": "Create Bill"})

def dashboard(request):
    context = {
        "doctor_count": Doctor.objects.count(),
        "patient_count": Patient.objects.count(),
        "appointment_count": Appointment.objects.count(),
        "total_revenue": sum(b.total_fee for b in Billing.objects.all() if b.total_fee)
    }
    return render(request, "dashboard.html", context)

def generate_time_choices():
    times = []
    for hour in range(0,24):
        for minute in (0,30):
            t = time(hour, minute)
            label = t.strftime("%I:%M %p")   # 12-hour AM/PM format
            times.append((t.strftime("%H:%M"), label))
    return times

from django.shortcuts import get_object_or_404


def update_patient(request, id):
    patient = get_object_or_404(Patient, id=id)
    form = PatientForm(request.POST or None, instance=patient)

    if form.is_valid():
        form.save()
        return redirect("patients")

    return render(request, "form.html", {"form": form, "title": "Update Patient"})


def delete_patient(request, id):
    patient = get_object_or_404(Patient, id=id)

    if request.method == "POST":
        patient.delete()
        return redirect("patients")

    return render(request, "delete_confirm.html", {"patient": patient})



def receipt(request, id):

    appointment = Appointment.objects.get(id=id)

    bill, created = Billing.objects.get_or_create(
        appointment=appointment
    )

    # ensure fee exists
    if bill.total_fee is None:
        doctor = appointment.doctor
        ptype = appointment.patient.patient_type.lower()

        if ptype == "emergency":
            bill.total_fee = doctor.emergency_fee
        else:
            bill.total_fee = doctor.normal_fee

        bill.save()

    return render(request, "receipt.html", {
        "appointment": appointment,
        "bill": bill
    })
def update_bill(request, id):
    bill = Billing.objects.get(id=id)

    if request.method == "POST":
        bill.status = request.POST["status"]
        bill.total_fee = request.POST["total_fee"]
        bill.save()

        return redirect("billing_list")  # must exist in urls.py

    return render(request, "edit_bill.html", {"bill": bill})

