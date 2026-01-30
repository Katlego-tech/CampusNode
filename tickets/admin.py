from django.contrib import admin
from .models import Profile, Ticket


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """
    Management portal for your 3-person team.
    """
    list_display = ('user', 'role_title', 'is_on_shift', 'last_shift_start')
    list_filter = ('is_on_shift', 'role_title')
    search_fields = ('user__username', 'user__email')

    # Bulk actions for the team
    actions = ['activate_shift', 'deactivate_shift']

    @admin.action(description="Force Clock-In selected technicians")
    def activate_shift(self, request, queryset):
        queryset.update(is_on_shift=True)

    @admin.action(description="Force Clock-Out (Study Mode) selected technicians")
    def deactivate_shift(self, request, queryset):
        queryset.update(is_on_shift=False)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    """
    The master log of all campus incidents.
    """
    list_display = ('id', 'workstation_id', 'status', 'student_email', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('workstation_id', 'student_email', 'description')
    readonly_fields = ('created_at', 'updated_at')

    # Organize fields into sections
    fieldsets = (
        ('Student Location', {
            'fields': ('student_user', 'student_email', 'workstation_id')
        }),
        ('Issue Details', {
            'fields': ('description', 'ai_response', 'status')
        }),
        ('Human Resolution', {
            'fields': ('assigned_tech', 'resolution_notes')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at')
        }),
    )