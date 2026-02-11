from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    """
    Extends the standard Django User. This is where your team's
    'Shift Status' is stored to protect your study hours.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    is_on_shift = models.BooleanField(default=False)
    role_title = models.CharField(max_length=100, default="IT Support Technician")
    last_shift_start = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} ({'ON SHIFT' if self.is_on_shift else 'STUDY MODE'})"


class Ticket(models.Model):
    """
    The main data structure for incidents. It tracks the AI's
    troubleshooting attempts and the physical workstation location.
    """
    STATUS_CHOICES = [
        ('AI', 'AI Processing'),
        ('OPEN', 'Escalated to Team'),
        ('BUSY', 'Being Attended'),
        ('DONE', 'Resolved'),
    ]

    # Student Identification
    # Set null=True to allow the 'limited functionality' for logged-out students
    student_user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='tickets')
    student_email = models.EmailField()
    workstation_id = models.CharField(max_length=50, help_text="e.g., LAB-01-PC05")

    # Issue Details
    description = models.TextField()
    ai_response = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='AI')

    # Team/Resolution Data
    assigned_tech = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='technician_tasks'
    )
    resolution_notes = models.TextField(blank=True, null=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Ticket {self.id} at {self.workstation_id}"


# --- SIGNALS ---
# These ensure that every time you create a User (for your team or students),
# a Profile is automatically created or updated.

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()


# --- CHATBOT MEMORY ---
import uuid

class ChatSession(models.Model):
    """
    Tracks a conversation session with the AI.
    Used for context window management and history.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Session {str(self.id)[:8]}..."


class ChatMessage(models.Model):
    """
    Individual messages within a chat session.
    """
    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System'),
    ]

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.role}: {self.content[:50]}..."


# --- TECHNICIAN ONBOARDING ---

class TechnicianInvite(models.Model):
    """
    Invitation codes for onboarding new support staff.
    """
    code = models.CharField(max_length=50, unique=True, default=uuid.uuid4)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_invites')
    is_used = models.BooleanField(default=False)
    used_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='used_invite')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Invite {self.code} ({'USED' if self.is_used else 'ACTIVE'})"