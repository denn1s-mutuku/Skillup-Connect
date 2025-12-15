from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

# Define the app name for URL reversing
app_name = 'users'

urlpatterns = [
    # Custom Registration View
    path('register/', views.StudentSignUpView.as_view(), name='register'),

    # Built-in Login/Logout Views
    path('login/', auth_views.LoginView.as_view(template_name='users/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),

    # Profile Views (Read-only and Edit)
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),  # NEW: Profile Editing Path
]