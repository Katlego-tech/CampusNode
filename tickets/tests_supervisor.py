from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from django.urls import reverse
from tickets.models import TechnicianInvite, Profile

class SupervisorTest(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Create groups
        self.tech_group, _ = Group.objects.get_or_create(name='Technicians')
        self.sup_group, _ = Group.objects.get_or_create(name='Supervisors')

        # Create Supervisor
        self.sup_user = User.objects.create_user(username='super', password='password')
        self.sup_user.groups.add(self.sup_group)
        self.sup_user.groups.add(self.tech_group)
        # Profile created by signal
        self.sup_user.profile.role_title = "Supervisor"
        self.sup_user.profile.save()

        # Create Technician
        self.tech_user = User.objects.create_user(username='tech', password='password')
        self.tech_user.groups.add(self.tech_group)
        # Profile created by signal

    def test_create_invite_permission(self):
        # Technician should fail
        self.client.login(username='tech', password='password')
        response = self.client.post(reverse('create_invite'))
        # Should redirect to login (if using strict decorators) or dashboard/permission denied
        # The user_passes_test decorator redirects to login_url by default if test fails
        self.assertNotEqual(response.status_code, 200) 
        
        # Supervisor should succeed
        self.client.login(username='super', password='password')
        count_before = TechnicianInvite.objects.count()
        response = self.client.post(reverse('create_invite'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(TechnicianInvite.objects.count(), count_before + 1)

    def test_offboard_technician(self):
        # Technician cannot offboard
        self.client.login(username='tech', password='password')
        response = self.client.post(reverse('offboard_technician', args=[self.sup_user.id]))
        self.assertNotEqual(response.status_code, 200)

        # Supervisor can offboard tech
        self.client.login(username='super', password='password')
        response = self.client.post(reverse('offboard_technician', args=[self.tech_user.id]), follow=True)
        self.assertEqual(response.status_code, 200)
        
        # Verify tech is inactive
        self.tech_user.refresh_from_db()
        self.assertFalse(self.tech_user.is_active)

    def test_dashboard_visibility(self):
        # Tech sees dashboard but no invite button
        self.client.login(username='tech', password='password')
        response = self.client.get(reverse('dashboard'))
        self.assertNotContains(response, 'Generate New Invite')
        self.assertNotContains(response, 'Team Oversight')

        # Supervisor sees everything
        self.client.login(username='super', password='password')
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Generate New Invite')
        self.assertContains(response, 'Team Oversight')
