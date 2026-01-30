from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Creates a Profile automatically when a new User is registered.
    Uses get_or_create to prevent IntegrityError (UNIQUE constraint)
    if the signal fires multiple times.
    """
    if created:
        Profile.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """
    Ensures that whenever the User object is updated,
    the related Profile is saved as well.
    """
    # Using hasattr is a safety check to ensure a profile exists
    # before trying to save it, preventing RelatedObjectDoesNotExist.
    if hasattr(instance, 'profile'):
        instance.profile.save()