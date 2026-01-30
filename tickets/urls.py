from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    # Student Paths
    path('', views.submit_ticket, name='home'),

    # Auth Paths
    path('login/', auth_views.LoginView.as_view(template_name='tickets/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Technician Paths
    path('dashboard/', views.technician_dashboard, name='dashboard'),
    path('shift/toggle/', views.toggle_shift, name='toggle_shift'),
    path('ticket/<int:ticket_id>/resolve/', views.resolve_ticket, name='resolve_ticket'),
    path('register/', views.register, name='register'),

]