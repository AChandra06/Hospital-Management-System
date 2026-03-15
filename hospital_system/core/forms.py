from django import forms
from .models import Doctor, Patient, Appointment, Billing
from datetime import time, datetime

def generate_time_choices():
    choices = []
    for hour in range(24):
        for minute in (0, 30):
            t = time(hour, minute)
            label = t.strftime("%I:%M %p")
            choices.append((t.strftime("%H:%M"), label))
    return choices


class DoctorForm(forms.ModelForm):
    TIME_CHOICES = generate_time_choices()

    start_time = forms.ChoiceField(choices=TIME_CHOICES)
    end_time = forms.ChoiceField(choices=TIME_CHOICES)

    class Meta:
        model = Doctor
        fields = "__all__"

class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = "__all__"

class AppointmentForm(forms.ModelForm):

    date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"})
    )

    time = forms.ChoiceField(
        choices=generate_time_choices()
    )

    class Meta:
        model = Appointment
        fields = ["patient"]


    def clean(self):
        cleaned = super().clean()
        date_val = cleaned.get("date")
        time_val = cleaned.get("time")

        if date_val and time_val:
            hour, minute = map(int, time_val.split(":"))
            cleaned["appointment_datetime"] = datetime.combine(
                date_val,
                time(hour, minute)
            )

        return cleaned
    
    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.appointment_datetime = self.cleaned_data["appointment_datetime"]
        if commit:
            obj.save()
        return obj

        

class BillingForm(forms.ModelForm):
    class Meta:
        model = Billing
        fields = "__all__"