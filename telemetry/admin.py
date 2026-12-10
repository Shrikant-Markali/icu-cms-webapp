from django.contrib import admin
from .models import (
    AlarmLog,
    Bed,
    BedTelemetryState,
    DoctorProfile,
    NibpCommandLog,
    Prescription,
)


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ('emp_id', 'user', 'topic_name', 'department', 'is_active_on_duty')
    search_fields = ('emp_id', 'topic_name', 'user__username', 'user__first_name', 'user__last_name')
    list_filter = ('department', 'is_active_on_duty')


@admin.register(Bed)
class BedAdmin(admin.ModelAdmin):
    list_display = (
        'bed_number',
        'ward_name',
        'assigned_doctor',
        'nibp_mode',
        'nibp_interval_minutes',
        'nibp_static_count',
        'nibp_is_running',
        'is_active',
    )
    list_filter = ('ward_name', 'nibp_mode', 'nibp_is_running', 'is_active', 'assigned_doctor')
    search_fields = ('bed_number', 'assigned_doctor__emp_id', 'assigned_doctor__topic_name')


@admin.register(BedTelemetryState)
class BedTelemetryStateAdmin(admin.ModelAdmin):
    list_display = (
        'bed',
        'patient_name',
        'patient_id',
        'hr',
        'spo2',
        'resp_rr',
        'nibp_sys',
        'nibp_dia',
        'nibp_mean',
        'last_packet_at',
    )
    search_fields = ('patient_name', 'patient_id', 'bed__bed_number')
    readonly_fields = ('updated_at',)


@admin.register(AlarmLog)
class AlarmLogAdmin(admin.ModelAdmin):
    list_display = ('triggered_at', 'bed', 'parameter', 'severity', 'message', 'acknowledged_by')
    list_filter = ('severity', 'bed', 'triggered_at')
    search_fields = ('parameter', 'message')


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'bed', 'doctor', 'ack_status', 'prescription_text')
    list_filter = ('ack_status', 'bed', 'doctor')
    search_fields = ('prescription_text', 'doctor__emp_id')


@admin.register(NibpCommandLog)
class NibpCommandLogAdmin(admin.ModelAdmin):
    list_display = (
        'created_at',
        'bed',
        'doctor',
        'mode',
        'action',
        'interval_minutes',
        'static_count',
        'ack_status',
    )
    list_filter = ('mode', 'action', 'ack_status', 'bed')
    search_fields = ('doctor__emp_id', 'ack_message')