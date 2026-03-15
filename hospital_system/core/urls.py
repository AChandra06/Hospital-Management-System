from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),

    path("doctors/", views.doctors, name="doctors"),
    path("doctors/add/", views.add_doctor, name="add_doctor"),

    path("patients/", views.patients, name="patients"),
    path("patients/add/", views.add_patient, name="add_patient"),

    path("appointments/", views.appointments, name="appointments"),
    path("appointments/add/", views.add_appointment, name="add_appointment"),
    path("billing/", views.billing_list, name="billing"),
    path("billing/add/", views.add_bill, name="add_bill"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("patients/update/<int:id>/", views.update_patient, name="update_patient"),
    path("patients/delete/<int:id>/", views.delete_patient, name="delete_patient"),
    path("receipt/<int:id>/", views.receipt, name="receipt"),
    path("billing/", views.billing_list, name="billing_list"),
    path("billing/edit/<int:id>/", views.update_bill, name="edit_bill"),
    
    
]