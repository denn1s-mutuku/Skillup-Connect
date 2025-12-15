from django.shortcuts import render, redirect
from django.views.generic import CreateView
from django.urls import reverse_lazy
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from .forms import StudentSignUpForm, UserEditForm, ProfileEditForm
from .models import Profile

# NEW: Import ResourceCompletion to count completed items
from learning_hub.models import Enrollment, LearningStreak, ResourceCompletion, Resource, Course
from django.db.models import Count


class StudentSignUpView(CreateView):
    """
    Handles displaying the registration form and creating a new user account.

    CRITICAL FIX: Overriding form_valid to prevent automatic login after signup,
    forcing the user to the login page for better UX flow.
    """
    model = User
    form_class = StudentSignUpForm
    template_name = 'users/register.html'
    # Change success URL to redirect to the login page instead of the dashboard
    success_url = reverse_lazy('users:login')

    def get_context_data(self, **kwargs):
        kwargs['title'] = 'Register for SkillUp Connect'
        return super().get_context_data(**kwargs)

    # FIX: Override form_valid to prevent automatic login
    def form_valid(self, form):
        """
        Saves the form but prevents the user from being logged in immediately
        by returning the super method result without passing the request object
        to the login logic (if it were implemented here). We ensure we simply
        return the standard redirect response after saving.
        """
        user = form.save()
        # Instead of calling super().form_valid(form) which auto-logs in:
        return redirect(self.success_url)  # Redirect to login page


@login_required
def profile_view(request):
    """Renders the user profile page and calculates dynamic stats."""

    # --- DYNAMIC STATS CALCULATION ---

    is_instructor = hasattr(request.user, 'profile') and request.user.profile.role == 'Instructor'

    # 1. Metric Calculation based on Role
    if is_instructor:
        # Metrics for Instructors (Creation/Management)
        resources_submitted_count = Resource.objects.filter(contributor=request.user).count()
        courses_created_count = Course.objects.filter(instructor=request.user).count()
        enrollment_count = 0  # Not relevant for instructor display
    else:
        # Metrics for Students (Learning/Completion)
        resources_submitted_count = 0
        courses_created_count = 0
        # Count ResourceCompletion objects (items completed)
        enrollment_count = ResourceCompletion.objects.filter(student=request.user).count()

    # 2. Learning Streak (Always calculated, but visibility controlled by template)
    try:
        streak = LearningStreak.objects.get(user=request.user)
        current_streak_days = streak.current_streak
    except LearningStreak.DoesNotExist:
        current_streak_days = 0

    # --- END DYNAMIC STATS CALCULATION ---

    context = {
        'user': request.user,
        'enrollment_count': enrollment_count,
        'resources_submitted_count': resources_submitted_count,
        'courses_created_count': courses_created_count,
        'current_streak_days': current_streak_days,
        'is_instructor': is_instructor,
        'title': f"{request.user.username}'s Profile"
    }

    return render(request, 'users/profile.html', context)


@login_required
@transaction.atomic
def edit_profile_view(request):
    """
    Handles displaying and processing the forms for editing the User and Profile models.
    """
    if request.method == 'POST':
        # Instantiates both forms with the POST data and the existing instance data
        user_form = UserEditForm(request.POST, instance=request.user)
        profile_form = ProfileEditForm(request.POST, request.FILES, instance=request.user.profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()

            # Future: Add success message here
            return redirect('users:profile')
    else:
        # GET request: Instantiates forms with the current user's data
        user_form = UserEditForm(instance=request.user)
        profile_form = ProfileEditForm(instance=request.user.profile)

    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'title': 'Edit Profile'
    }
    return render(request, 'users/edit_profile.html', context)