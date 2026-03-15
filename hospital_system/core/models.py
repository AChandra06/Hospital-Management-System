from django.db import models
from datetime import datetime
from django.core.exceptions import ValidationError

class Doctor(models.Model):
    name = models.CharField(max_length=100)
    specialization = models.CharField(max_length=100)
    start_time = models.TimeField()
    end_time = models.TimeField()
    normal_fee = models.IntegerField(null=True, blank=True)
    emergency_fee = models.IntegerField(null=True, blank=True)
    cabin = models.CharField(max_length=10, null=True, blank=True)

    def clean(self):
        if self.start_time and self.end_time:
            start = datetime.combine(datetime.today(), self.start_time, )
            end = datetime.combine(datetime.today(), self.end_time)

            if end <= start:
                raise ValidationError("End time must be after start time")

    def __str__(self):
        return self.name


class Patient(models.Model):

    PATIENT_TYPE_CHOICES = [
        ("Normal", "Normal"),
        ("Emergency", "Emergency"),
    ]

    name = models.CharField(max_length=100)
    age = models.IntegerField()
    problem = models.TextField()

    patient_type = models.CharField(
        max_length=20,
        choices=PATIENT_TYPE_CHOICES,
        default="Normal"
    )

    def __str__(self):
        return self.name

class Appointment(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)
    appointment_datetime = models.DateTimeField()



    def __str__(self):
        return f"{self.patient} with {self.doctor}"
    
class Billing(models.Model):
    appointment = models.OneToOneField(
        "Appointment",
        on_delete=models.CASCADE,
        related_name="bill"
    )
    total_fee = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=10, default="pending")

    def save(self, *args, **kwargs):
        if Billing.objects.filter(appointment=self.appointment).exclude(pk=self.pk).exists():
            return  # prevents duplicate creation silently
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.appointment.patient.name} - ₹{self.total_fee}"