import os
import httpx
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from asgiref.sync import sync_to_async
from .models import Ticket, Profile
from .llm import CampusBrain


# --- HELPERS ---

def is_tech(user):
    """Checks if the user belongs to the Technicians or Supervisors group, or is an admin."""
    return user.groups.filter(name__in=['Technicians', 'Supervisors']).exists() or user.is_superuser

def is_supervisor(user):
    """Checks if the user belongs to the Supervisors group or is an admin."""
    return user.groups.filter(name='Supervisors').exists() or user.is_superuser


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
        
        user_id = user_instance.id if user_instance else "None"
        ai_text = f"User Report ID: {user_id}\n\nWorkstation ID: {workstation}\n\n{ai_text}"

        # 2. Check Shift Status (Wrapped)
        # If any tech is on shift, bypass AI auto-handling status (but keep AI response)
        any_tech_online = await sync_to_async(lambda: Profile.objects.filter(is_on_shift=True).exists())()
        
        # Determine Status
        if any_tech_online:
            status = 'OPEN' # Human is here to handle it
        else:
            status = 'OPEN' if 'ESCALATE' in ai_text.upper() else 'AI'

        # 3. Save Ticket (Wrapped for DB safety)
        ticket = await sync_to_async(Ticket.objects.create)(
            student_user=user_instance,
            student_email=email,
            workstation_id=workstation,
            description=description,
            ai_response=ai_text,
            status=status
        )

        return await sync_to_async(render)(request, 'tickets/status.html', {'ticket': ticket})

    return await sync_to_async(render)(request, 'tickets/index.html')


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
    active_tickets = Ticket.objects.filter(status__in=['OPEN', 'BUSY']).order_by('-created_at')
    resolved_tickets = Ticket.objects.filter(status__in=['DONE', 'CLOSED']).order_by('-updated_at')[:50] # Show last 50

    return render(request, 'tickets/dashboard.html', {
        'active_tickets': active_tickets,
        'resolved_tickets': resolved_tickets,
        'on_shift': request.user.profile.is_on_shift,
        'is_supervisor': is_supervisor(request.user),
        'team_members': User.objects.filter(groups__name='Technicians').exclude(id=request.user.id) if is_supervisor(request.user) else None,
        'active_invites': TechnicianInvite.objects.filter(is_used=False) if is_supervisor(request.user) else None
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


# --- CHATBOT API ---

from django.http import JsonResponse
import json
from .models import ChatSession

async def chat_api(request):
    """
    Async API endpoint for the chatbot.
    Accepts JSON: { "message": "...", "session_id": "..." }
    Returns JSON: { "response": "...", "session_id": "..." }
    """
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
        user_message = data.get('message')
        session_id = data.get('session_id')
        
        # Create new session if none provided
        if not session_id:
            session = await sync_to_async(ChatSession.objects.create)()
            session_id = str(session.id)
        
        # Process with Brain
        brain = CampusBrain()
        ai_response = await brain.chat_async(session_id, user_message)
        
        return JsonResponse({
            "response": ai_response,
            "session_id": session_id
        })
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# --- ONBOARDING VIEWS ---

from django.contrib.auth.models import Group
from .models import TechnicianInvite

def onboard(request):
    """
    Register a new technician using an invite code.
    """
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        code = request.POST.get('invite_code')

        try:
            invite = TechnicianInvite.objects.get(code=code, is_used=False)
        except TechnicianInvite.DoesNotExist:
            return render(request, 'tickets/onboard.html', {'error': 'Invalid or used invitation code.'})

        # Create User
        try:
            user = User.objects.create_user(username=username, password=password)
            
            # Add to Technicians Group
            tech_group, _ = Group.objects.get_or_create(name='Technicians')
            user.groups.add(tech_group)
            
            # Update Profile role
            user.profile.role_title = "IT Technician"
            user.profile.save()
            
            # Mark Invite Used
            invite.is_used = True
            invite.used_by = user
            invite.save()

            login(request, user)
            messages.success(request, f"Welcome to the team, {username}!")
            return redirect('dashboard')

        except Exception as e:
            return render(request, 'tickets/onboard.html', {'error': f"Error creating account: {str(e)}"})

    return render(request, 'tickets/onboard.html')


@login_required
@user_passes_test(is_supervisor)
def create_invite(request):
    """
    Allow existing technicians/admins to generate invite codes.
    """
    if request.method == 'POST':
        invite = TechnicianInvite.objects.create(created_by=request.user)
        messages.success(request, f"Generated Invite Code: {invite.code}")
        return redirect('dashboard')
    
    return redirect('dashboard')


@login_required
@user_passes_test(is_supervisor)
def offboard_technician(request, user_id):
    """
    Deactivates a technician's account, preventing login.
    """
    if request.method == 'POST':
        tech_to_remove = get_object_or_404(User, id=user_id)
        
        # Don't allow self-offboarding via this view (safety check)
        if tech_to_remove.id == request.user.id:
            messages.error(request, "You cannot offboard yourself.")
            return redirect('dashboard')

        # Deactivate
        tech_to_remove.is_active = False
        tech_to_remove.save()
        
        # Log them out if they are currently logged in? 
        # (Django doesn't easily support force logout of other users without session manipulation, 
        # but is_active=False prevents future requests)
        
        messages.success(request, f"Technician {tech_to_remove.username} has been offboarded.")
        
    return redirect('dashboard')