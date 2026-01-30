import os
import httpx
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from asgiref.sync import sync_to_async
from .models import Ticket, Profile
from .llm import CampusBrain


# --- HELPERS ---

def is_tech(user):
    """Checks if the user belongs to the Technicians group or is an admin."""
    return user.groups.filter(name='Technicians').exists() or user.is_superuser


# --- PUBLIC / STUDENT VIEWS (ASYNC) ---

async def submit_ticket(request):
    """
    The main student landing page. Uses async for non-blocking AI triage.
    Wraps DB and User property access in sync_to_async for safety.
    """
    # Check auth safely in async context
    is_auth = await sync_to_async(lambda: request.user.is_authenticated)()

    if request.method == "POST":
        description = request.POST.get('description')
        workstation = request.POST.get('workstation_id')

        if is_auth:
            email = await sync_to_async(lambda: request.user.email)()
            user_instance = request.user
        else:
            email = request.POST.get('email', 'anonymous@campus.edu')
            user_instance = None

        # 1. Non-blocking AI Triage via Ollama
        brain = CampusBrain()
        ai_text, _ = await brain.triage_issue_async(description, workstation)

        # 2. Save Ticket (Wrapped for DB safety)
        ticket = await sync_to_async(Ticket.objects.create)(
            student_user=user_instance,
            student_email=email,
            workstation_id=workstation,
            description=description,
            ai_response=ai_text,
            status='OPEN' if 'ESCALATE' in ai_text.upper() else 'AI'
        )

        return render(request, 'tickets/status.html', {'ticket': ticket})

    return render(request, 'tickets/index.html')


# --- AUTHENTICATION VIEWS (SYNC) ---

def register(request):
    """Standard sync view for user registration."""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Profile is created via signals.py automatically
            login(request, user)
            messages.success(request, f"Welcome to CampusNode, {user.username}!")
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'tickets/register.html', {'form': form})


# --- TECHNICIAN VIEWS (SYNC) ---
# These are run in Daphne's sync thread pool, so standard ORM is fine.

@login_required
@user_passes_test(is_tech)
def technician_dashboard(request):
    """The command center for the 3-person team."""
    tickets = Ticket.objects.filter(status__in=['OPEN', 'BUSY']).order_by('created_at')

    return render(request, 'tickets/dashboard.html', {
        'tickets': tickets,
        'on_shift': request.user.profile.is_on_shift
    })


@login_required
@user_passes_test(is_tech)
def toggle_shift(request):
    """Toggles the 'Live' status for the campus-wide study shield."""
    if request.method == "POST":
        profile = request.user.profile
        profile.is_on_shift = not profile.is_on_shift

        if profile.is_on_shift:
            profile.last_shift_start = timezone.now()

        profile.save()
    return redirect('dashboard')


@login_required
@user_passes_test(is_tech)
def resolve_ticket(request, ticket_id):
    """Final step to close an incident with physical resolution notes."""
    ticket = get_object_or_404(Ticket, id=ticket_id)

    if request.method == "POST":
        ticket.resolution_notes = request.POST.get('notes')
        ticket.status = 'DONE'
        ticket.assigned_tech = request.user
        ticket.save()
        messages.success(request, f"Ticket #{ticket.id} resolved.")
        return redirect('dashboard')

    return render(request, 'tickets/resolve.html', {'ticket': ticket})