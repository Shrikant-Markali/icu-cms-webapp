from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from telemetry.models import Bed, BedTelemetryState, DoctorProfile

User = get_user_model()


class Command(BaseCommand):
    help = "Seeds ICU1 Beds 1..16, initial telemetry states, and a sample doctor profile if missing."

    def handle(self, *args, **options):
        # 1. Create a default test doctor (Dr. Sharma) if no DoctorProfile exists yet
        doctor_user, user_created = User.objects.get_or_create(
            username='dr_sharma',
            defaults={
                'first_name': 'Rohan',
                'last_name': 'Sharma',
                'email': 'dr.sharma@hospital.local',
            },
        )
        if user_created:
            doctor_user.set_password('Doctor@1234')
            doctor_user.save()
            self.stdout.write(self.style.SUCCESS("Created User 'dr_sharma' (password: Doctor@1234)"))

        doctor_profile, profile_created = DoctorProfile.objects.get_or_create(
            user=doctor_user,
            defaults={
                'emp_id': 'DOC101',
                'topic_name': 'Sharma',
                'department': 'ICU1',
                'is_active_on_duty': True,
            },
        )
        if profile_created:
            self.stdout.write(self.style.SUCCESS("Created DoctorProfile 'Sharma' (ICU1/DoctorSharma/...)"))

        # 2. Seed Beds 1..16 and attach an initial BedTelemetryState row to each
        beds_created = 0
        for bed_num in range(1, 17):
            bed, created = Bed.objects.get_or_create(
                bed_number=bed_num,
                defaults={
                    'ward_name': 'ICU1',
                    'assigned_doctor': doctor_profile if bed_num <= 4 else None,
                    'is_active': True,
                    'nibp_mode': 'manual',
                },
            )
            BedTelemetryState.objects.get_or_create(bed=bed)
            if created:
                beds_created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"ICU1 Ward seed complete: {beds_created} new beds created (total 16 beds active)."
            )
        )