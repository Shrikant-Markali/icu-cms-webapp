from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class DoctorProfile(models.Model):
    """Maps a logged-in Django user to their hospital ID and MQTT topic prefix."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='doctor_profile',
    )
    emp_id = models.CharField(max_length=50, unique=True)
    topic_name = models.CharField(
        max_length=64,
        unique=True,
        help_text="Exact doctor segment used in MQTT topics: ICU1/Doctor<topic_name>/Bed<N>",
    )
    department = models.CharField(max_length=100, default='ICU1')
    is_active_on_duty = models.BooleanField(default=True)

    def __str__(self):
        return f"Dr. {self.user.get_full_name() or self.user.username} ({self.emp_id})"


class Bed(models.Model):
    """Represents ICU beds 1..16 and tracks active NIBP operating mode."""
    NIBP_MODE_CHOICES = [
        ('manual', 'Manual (On-Demand)'),
        ('auto', 'Auto (Interval Scheduled)'),
        ('static', 'Static (Back-to-Back Burst)'),
    ]

    ward_name = models.CharField(max_length=32, default='ICU1')
    bed_number = models.PositiveSmallIntegerField(
        unique=True,
        validators=[MinValueValidator(1), MaxValueValidator(16)],
    )
    assigned_doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_beds',
    )
    is_active = models.BooleanField(default=True)

    # Current NIBP mode state for UI badge & safety tracking
    nibp_mode = models.CharField(
        max_length=16,
        choices=NIBP_MODE_CHOICES,
        default='manual',
    )
    nibp_interval_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    nibp_static_count = models.PositiveSmallIntegerField(null=True, blank=True)
    nibp_is_running = models.BooleanField(default=False)

    class Meta:
        ordering = ['bed_number']

    def __str__(self):
        return f"{self.ward_name} - Bed {self.bed_number}"


class BedTelemetryState(models.Model):
    """Stores latest merged /full + /vitals telemetry snapshot per bed."""
    bed = models.OneToOneField(
        Bed,
        on_delete=models.CASCADE,
        related_name='telemetry_state',
    )

    # Patient demographics (from /full)
    patient_id = models.CharField(max_length=64, blank=True, default='')
    patient_name = models.CharField(max_length=120, blank=True, default='')
    patient_age = models.CharField(max_length=16, blank=True, default='')
    patient_gender = models.CharField(max_length=16, blank=True, default='')

    # Live numeric vitals (merged from /full and /vitals)
    hr = models.IntegerField(null=True, blank=True)
    spo2 = models.IntegerField(null=True, blank=True)
    resp_rr = models.IntegerField(null=True, blank=True)
    nibp_sys = models.IntegerField(null=True, blank=True)
    nibp_dia = models.IntegerField(null=True, blank=True)
    nibp_mean = models.IntegerField(null=True, blank=True)
    temp = models.FloatField(null=True, blank=True)

    # Structured JSON payloads from /full (waveforms, active alarms, thresholds)
    waveforms_json = models.JSONField(default=dict, blank=True)
    alarms_json = models.JSONField(default=list, blank=True)
    alarm_settings_json = models.JSONField(default=dict, blank=True)

    # Used to enforce the 2-second stale data timeout
    last_packet_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Telemetry State - {self.bed}"


class AlarmLog(models.Model):
    """Historical log of physiological/technical alarms (severity 1..3)."""
    SEVERITY_CHOICES = [
        (0, 'Normal / Clear'),
        (1, 'Low (Cyan)'),
        (2, 'Medium (Yellow)'),
        (3, 'High (Red)'),
    ]

    bed = models.ForeignKey(Bed, on_delete=models.CASCADE, related_name='alarm_logs')
    parameter = models.CharField(max_length=64)
    message = models.CharField(max_length=255)
    severity = models.PositiveSmallIntegerField(choices=SEVERITY_CHOICES, default=1)
    triggered_at = models.DateTimeField(auto_now_add=True)
    acknowledged_by = models.ForeignKey(
        DoctorProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    acknowledged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-triggered_at']

    def __str__(self):
        return f"[{self.get_severity_display()}] {self.bed} - {self.parameter}"


class Prescription(models.Model):
    """Audit log of remote prescriptions sent via /mobilePrescriptionToDesktop."""
    STATUS_CHOICES = [
        ('pending', 'Sent / Awaiting CMS Ack'),
        ('success', 'Acknowledged by CMS'),
        ('failed', 'Failed'),
    ]

    bed = models.ForeignKey(Bed, on_delete=models.CASCADE, related_name='prescriptions')
    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.SET_NULL,
        null=True,
        related_name='prescriptions',
    )
    prescription_text = models.TextField()
    ack_status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='pending')
    ack_message = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Rx for {self.bed} by {self.doctor} ({self.ack_status})"


class NibpCommandLog(models.Model):
    """Audit log of Manual, Auto, and Static NIBP commands sent via /mobileToDesktop."""
    ACTION_CHOICES = [
        ('start', 'Start'),
        ('stop', 'Stop'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Sent / Awaiting CMS Ack'),
        ('success', 'Acknowledged by CMS'),
        ('failed', 'Failed'),
    ]

    bed = models.ForeignKey(Bed, on_delete=models.CASCADE, related_name='nibp_commands')
    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.SET_NULL,
        null=True,
        related_name='nibp_commands',
    )
    mode = models.CharField(max_length=16, choices=Bed.NIBP_MODE_CHOICES)
    action = models.CharField(max_length=16, choices=ACTION_CHOICES)
    interval_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    static_count = models.PositiveSmallIntegerField(null=True, blank=True)
    ack_status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='pending')
    ack_message = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"NIBP [{self.mode}:{self.action}] on {self.bed} ({self.ack_status})"