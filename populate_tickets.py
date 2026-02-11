
import os
import django
import random
from datetime import timedelta
from django.utils import timezone

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "campusnode_project.settings")
django.setup()

from tickets.models import Ticket

def create_tickets():
    print("Creating sample tickets...")
    
    # Unresolved Tickets
    unresolved_data = [
        ("OPEN", "LAB-02-PC12", "student1@test.edu", "Screen is flickering constantly.", "Try checking the cable connection."),
        ("OPEN", "LIB-03-WK01", "student2@test.edu", "Keyboard missing 'E' key.", "Replacement required."),
        ("BUSY", "CAF-01-POS2", "staff@test.edu", "POS terminal frozen.", "Restarting the device remotely."),
        ("AI", "DORM-A-101", "impatient@test.edu", "Internet is slow.", "Network congestion detected."),
        ("OPEN", "LAB-01-PC01", "newbie@test.edu", "Cannot login to Windows.", "Resetting profile."),
    ]

    for status, workstation, email, desc, ai_resp in unresolved_data:
        Ticket.objects.create(
            status=status,
            workstation_id=workstation,
            student_email=email,
            description=desc,
            ai_response=ai_resp
        )
    
    # Resolved Tickets
    resolved_data = [
        ("DONE", "OH-01-PRN1", "prof@test.edu", "Printer out of paper.", "Refilled paper trays."),
        ("CLOSED", "LAB-02-PC05", "student3@test.edu", "Mouse not working.", "Replaced mouse."),
        ("DONE", "GYM-01-SND1", "coach@test.edu", "Sound system buzzing.", "Fixed grounding issue."),
        ("DONE", "ADM-01-SRV1", "admin@test.edu", "Server fan loud.", "Cleaned dust filter."),
        ("DONE", "DORM-B-202", "resident@test.edu", "Wi-Fi login error.", "Password reset."),
    ]

    for status, workstation, email, desc, resolution in resolved_data:
        t = Ticket.objects.create(
            status=status,
            workstation_id=workstation,
            student_email=email,
            description=desc,
            ai_response="Automated triage complete.",
            resolution_notes=resolution
        )
        # Backdate created_at for variety
        t.created_at = timezone.now() - timedelta(hours=random.randint(1, 48))
        t.save()

    print(f"Created {len(unresolved_data)} unresolved and {len(resolved_data)} resolved tickets.")

if __name__ == "__main__":
    create_tickets()
