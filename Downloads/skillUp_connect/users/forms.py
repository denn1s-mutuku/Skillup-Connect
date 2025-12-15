from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.contrib.auth.models import User
from .models import Profile, USER_ROLES


# --- 1. Registration Form (Existing & Working) ---
class StudentSignUpForm(UserCreationForm):
    """
    Custom form for new user registration.
    """
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)

    @transaction.atomic
    def save(self):
        """
        Saves the new User and relies on the post_save signal to create the linked Profile object.
        """
        user = super().save(commit=False)
        user.email = self.cleaned_data.get('email')
        user.save()
        # Profile creation logic is handled by the signal in users/models.py
        return user


# --- 2. User Editing Form (NEW: For editing Django User fields) ---

class UserEditForm(forms.ModelForm):
    """
    Form for editing non-password related fields of the standard User model.
    """

    class Meta:
        model = User
        # Allow editing username and email
        fields = ['username', 'email']


# --- 3. Profile Editing Form (NEW: For editing custom Profile fields) ---

class ProfileEditForm(forms.ModelForm):
    """
    Form for editing fields on the custom Profile model (bio, picture).
    """

    # NOTE: Role is typically not edited by the user, but by an administrator.
    class Meta:
        model = Profile
        fields = ['profile_picture', 'bio']