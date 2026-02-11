from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from tickets.models import Profile

class Command(BaseCommand):
    help = 'Creates a new Supervisor account'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str)
        parser.add_argument('password', type=str)

    def handle(self, *args, **kwargs):
        username = kwargs['username']
        password = kwargs['password']

        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.ERROR(f'User "{username}" already exists'))
            return

        user = User.objects.create_user(username=username, password=password)
        
        # Create groups if they don't exist
        supervisor_group, _ = Group.objects.get_or_create(name='Supervisors')
        tech_group, _ = Group.objects.get_or_create(name='Technicians')
        
        # Add to both groups (Supervisors need access to tech dashboard)
        user.groups.add(supervisor_group)
        user.groups.add(tech_group)
        
        # Update Profile
        # Profile is created by signal, so we just get it
        if not hasattr(user, 'profile'):
             Profile.objects.create(user=user)
             
        user.profile.role_title = "Supervisor"
        user.profile.save()

        self.stdout.write(self.style.SUCCESS(f'Successfully created supervisor "{username}"'))
