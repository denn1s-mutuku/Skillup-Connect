from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

# Tuple defining user roles (useful for checking permissions)
USER_ROLES = (
    ('Student', 'Student'),
    ('Instructor', 'Instructor'),
)


class Profile(models.Model):
    """
    Extends the default Django User model to add specific fields
    for SkillUp Connect, such as role and profile picture.
    """
    # Link the profile to the default User model
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    # Custom fields for SkillUp Connect
    role = models.CharField(
        max_length=10,
        choices=USER_ROLES,
        default='Student',
        help_text="Designates whether the user is a student or an instructor."
    )
    profile_picture = models.ImageField(
        upload_to='profile_pics/',
        blank=True,
        null=True,
        help_text="Optional profile image."
    )
    bio = models.TextField(
        max_length=500,
        blank=True,
        help_text="A short biography or description."
    )

    def __str__(self):
        return f'{self.user.username} Profile'


# --- Signal Functions to Auto-Create/Save Profile ---
# These ensure a Profile object is automatically created or updated whenever
# a standard Django User is created or saved.

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Creates a Profile object when a new User is created."""
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Saves the Profile object when the associated User is saved."""
    instance.profile.save()