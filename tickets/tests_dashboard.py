from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from django.urls import reverse
from tickets.models import TechnicianInvite, Profile

class DashboardTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.username = 'tech'
        self.password = 'password'
        self.user = User.objects.create_user(username=self.username, password=self.password)
        
        # Make user a technician and supervisor
        tech_group, _ = Group.objects.get_or_create(name='Technicians')
        sup_group, _ = Group.objects.get_or_create(name='Supervisors')
        self.user.groups.add(tech_group, sup_group)
        self.user.save()
        
        # Ensure profile exists (handled by signals but good to be sure)
        if not hasattr(self.user, 'profile'):
            Profile.objects.create(user=self.user)

    def test_dashboard_has_invite_button(self):
        self.client.login(username=self.username, password=self.password)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Generate New Invite')
        # Check for form action
        self.assertContains(response, 'action="/generate-invite/"') 

    def test_generate_invite(self):
        self.client.login(username=self.username, password=self.password)
        count_before = TechnicianInvite.objects.count()
        response = self.client.post(reverse('create_invite'), follow=True) # follow redirect
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(TechnicianInvite.objects.count(), count_before + 1)
        
        # Check success message
        # Messages framework stores messages in the request, and they are rendered in the template
        # However, accessing context['messages'] in test client response only works if the view renders a template directly with context
        # Here we follow redirect, so we land on dashboard again.
        messages = list(response.context['messages'])
        self.assertTrue(any("Generated Invite Code" in str(m) for m in messages))
