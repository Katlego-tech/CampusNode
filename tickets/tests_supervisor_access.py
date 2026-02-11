from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from django.urls import reverse
from tickets.models import Profile

class SupervisorAccessTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.sup_group, _ = Group.objects.get_or_create(name='Supervisors')
        self.tech_group, _ = Group.objects.get_or_create(name='Technicians')

        # Create Supervisor who is NOT in Technicians group
        self.pure_supervisor = User.objects.create_user(username='pure_super', password='password')
        self.pure_supervisor.groups.add(self.sup_group)
        # Profile creation via signal
        self.pure_supervisor.profile.role_title = "Supervisor"
        self.pure_supervisor.profile.save()

    def test_supervisor_can_access_dashboard(self):
        self.client.login(username='pure_super', password='password')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Technician Dashboard')

    def test_supervisor_can_resolve_ticket(self):
        # Create a ticket first? (Not strictly needed to check permission on the view, 
        # but resolve_ticket view needs a valid ticket_id to not 404)
        from tickets.models import Ticket
        ticket = Ticket.objects.create(
            student_email='student@example.com',
            description='Test issue',
            workstation_id='LAB-01'
        )
        
        self.client.login(username='pure_super', password='password')
        response = self.client.get(reverse('resolve_ticket', args=[ticket.id]))
        self.assertEqual(response.status_code, 200)
