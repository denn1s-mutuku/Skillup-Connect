from djongo import models
from django.contrib.auth.models import User
from users.models import Profile  # Import the Profile model from your users app


# --- 1. EMBEDDED MODEL FOR RESOURCE METADATA ---

class ResourceTag(models.Model):
    # ... (content remains the same) ...
    name = models.CharField(max_length=50, help_text="e.g., Python, Data Science, Video, Beginner")
    value = models.CharField(max_length=100, help_text="Specific tag value, e.g., 'Web Design' or 'Intermediate'")

    class Meta:
        abstract = True

    def __str__(self):
        return f"{self.name}: {self.value}"


# --- 2. MAIN RESOURCE MODEL ---

class Resource(models.Model):
    # ... (content remains the same) ...
    contributor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submitted_resources')
    title = models.CharField(max_length=255)
    description = models.TextField()
    external_url = models.URLField(max_length=2000)

    tags = models.ArrayField(
        model_container=ResourceTag,
        help_text="Structured tags: Skill, Difficulty, Type, etc."
    )

    community_ratings = models.JSONField(
        default=list,
        help_text="Stores embedded documents for user reviews and ratings (user_id, score, text)."
    )

    date_submitted = models.DateTimeField(auto_now_add=True)
    is_verified = models.BooleanField(default=False)

    dynamic_metadata = models.JSONField(
        default=dict,
        blank=True,
        null=True,
        help_text="Flexible field for resource-specific data (e.g., {'video_length': '20m'}, {'ISBN': '12345'})."
    )

    def __str__(self):
        return self.title


# --- 3. RESOURCE COMPLETION MODEL ---

class ResourceCompletion(models.Model):
    # ... (content remains the same) ...
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='completed_resources')
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE)
    date_completed = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'resource')

    def __str__(self):
        return f'{self.student.username} completed {self.resource.title}'


# --- 4. RESOURCE REVIEW/RATING MODEL (NEW) ---

class Review(models.Model):
    """
    Stores user ratings (1-5 stars) and optional comments for a resource.
    """
    RATING_CHOICES = [
        (1, '1 - Poor'),
        (2, '2 - Fair'),
        (3, '3 - Good'),
        (4, '4 - Very Good'),
        (5, '5 - Excellent'),
    ]

    resource = models.ForeignKey(Resource, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    rating = models.IntegerField(choices=RATING_CHOICES)
    comment = models.TextField(blank=True, null=True, max_length=500)

    date_reviewed = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('resource', 'user')  # Ensure a user can only review a resource once

    def __str__(self):
        return f'{self.user.username} rated {self.resource.title} with {self.rating} stars'


# --- 5. COURSE (Learning Path) MODEL ---

class Course(models.Model):
    # ... (content remains the same) ...
    instructor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_courses')
    title = models.CharField(max_length=255)
    summary = models.TextField()

    resources = models.ArrayReferenceField(
        to=Resource,
        on_delete=models.CASCADE,
        help_text="An ordered list of resources that make up this learning path."
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


# --- 6. ENROLLMENT (User Tracking) MODEL ---

class Enrollment(models.Model):
    # ... (content remains the same) ...
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE)

    progress = models.JSONField(
        default=dict,
        help_text="Tracking resource completion: {'resource_id': {'complete': True, 'date': '...'}, ...}"
    )

    enrolled_at = models.DateTimeField(auto_now_add=True)
    is_completed = models.BooleanField(default=False)

    class Meta:
        unique_together = ('student', 'course')

    def __str__(self):
        return f'{self.student.username} enrolled in {self.course.title}'


# --- 7. LEARNING STREAK (Gamification) MODEL ---

class LearningStreak(models.Model):
    # ... (content remains the same) ...
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    current_streak = models.IntegerField(default=0)
    last_completed_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f'{self.user.username} - Streak: {self.current_streak} days'