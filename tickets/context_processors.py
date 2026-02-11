from asgiref.sync import async_to_sync, sync_to_async
from .models import Profile
from .views import is_tech, is_supervisor

def user_permissions(request):
    """
    Adds permission flags to all templates.
    """
    if not request.user.is_authenticated:
        return {
            'is_tech': False,
            'is_supervisor': False
        }
    
    return {
        'is_tech': is_tech(request.user),
        'is_supervisor': is_supervisor(request.user)
    }

def shift_status(request):
    """
    Makes 'any_techs_online' available in all templates globally.
    Wrapped in sync_to_async to prevent SynchronousOnlyOperation
    during async view rendering.
    """

    # Define a small sync function to do the DB work
    def get_active_status():
        active_techs = Profile.objects.filter(is_on_shift=True)
        return {
            'any_techs_online': active_techs.exists(),
            'on_shift_count': active_techs.count(),
        }

    # Because Context Processors are called by Django's template engine
    # (which is sync), we must execute this carefully if an event loop is running.
    # We use sync_to_async for the DB call, but then immediately
    # async_to_sync to return the dictionary Django expects.
    try:
        # This handles the case where we are in an async view
        status = async_to_sync(sync_to_async(get_active_status, thread_sensitive=True))()
        return status
    except Exception:
        # Fallback if the user is not logged in or DB is locked
        return {
            'any_techs_online': False,
            'on_shift_count': 0,
        }