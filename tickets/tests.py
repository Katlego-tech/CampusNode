from django.test import AsyncClient, TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from unittest.mock import patch
from tickets.llm import CampusBrain

class SubmitTicketTest(TestCase):
    @patch.object(CampusBrain, 'triage_issue_async')
    async def test_submit_ticket_anonymous(self, mock_triage):
        mock_triage.return_value = ("Test response", "PC-01")
        client = AsyncClient()
        response = await client.post(reverse('home'), {
            'description': 'My computer is broken. Please ESCALATE this issue.',
            'workstation_id': 'PC-01',
            'email': 'student@example.com'
        })
        self.assertEqual(response.status_code, 200)
        from tickets.models import Ticket
        ticket = await Ticket.objects.aget(workstation_id='PC-01')
        self.assertIn("User Report ID: None", ticket.ai_response)
        self.assertIn("Workstation ID: PC-01", ticket.ai_response)

    @patch.object(CampusBrain, 'triage_issue_async')
    async def test_submit_ticket_authenticated(self, mock_triage):
        mock_triage.return_value = ("Test response", "PC-02")
        user = await User.objects.acreate_user(username='student_user', password='password', email='student@campus.edu')
        client = AsyncClient()
        await client.aforce_login(user)
        response = await client.post(reverse('home'), {
            'description': 'Help me with my project.',
            'workstation_id': 'PC-02'
        })
        self.assertEqual(response.status_code, 200)
        from tickets.models import Ticket
        ticket = await Ticket.objects.aget(workstation_id='PC-02')
        self.assertIn(f"User Report ID: {user.id}", ticket.ai_response)
        self.assertIn("Workstation ID: PC-02", ticket.ai_response)



