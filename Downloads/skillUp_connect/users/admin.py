from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Profile


# 1. Define an inline admin descriptor for Profile model
# This allows the Profile fields to be edited directly on the User change page.
class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile (SkillUp Role & Bio)'
    # Display the role field clearly for admin editing
    fields = ('role', 'profile_picture', 'bio')


# 2. Re-register UserAdmin
class UserAdmin(BaseUserAdmin):
    """
    Custom UserAdmin that includes the Profile model inline.
    This allows admins to manage user roles directly on the User page.
    """
    inlines = (ProfileInline,)

    # We must ensure all required fields from the base UserAdmin are present.
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'get_role')

    def get_role(self, obj):
        """Displays the SkillUp role directly in the User list view."""
        # Use a try/except block to handle cases where a Profile might not exist yet
        try:
            return obj.profile.role
        except Profile.DoesNotExist:
            return "N/A"

    get_role.short_description = 'SkillUp Role'


# 3. Unregister the original User model and register the new one
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

# 4. Register the Profile model separately (optional, but good practice)
admin.site.register(Profile)