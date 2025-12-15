from django.contrib import admin
from .models import Resource, Course, Review, Enrollment, ResourceCompletion
from django.db import transaction


# 1. Define Resource Admin Configuration
@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ('title', 'contributor', 'date_submitted', 'is_verified')
    list_filter = ('is_verified', 'date_submitted')
    search_fields = ('title', 'description', 'contributor__username')
    actions = ['verify_resources', 'unverify_resources']  # Standard actions

    # Custom actions for verification
    def verify_resources(self, request, queryset):
        queryset.update(is_verified=True)
        self.message_user(request, "Selected resources were successfully marked as verified.")

    verify_resources.short_description = "Mark selected resources as verified"

    def unverify_resources(self, request, queryset):
        queryset.update(is_verified=False)
        self.message_user(request, "Selected resources were successfully marked as pending review.")

    unverify_resources.short_description = "Mark selected resources as pending review"


# 2. Define Course Admin Configuration
@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    # CRITICAL FIX: Removed 'resource_count' from list_display AND removed the method definition entirely
    list_display = ('title', 'instructor', 'created_at')
    list_filter = ('instructor', 'created_at')
    search_fields = ('title', 'summary', 'instructor__username')

    # FIX: Add our custom delete action to the standard actions list
    actions = ['force_delete_selected']

    # FIX: Use traditional method for defining Admin Actions (Django 3.1 compatible)
    def force_delete_selected(self, request, queryset):
        """Forces deletion of selected objects without relying on Django's complex delete view."""
        with transaction.atomic():
            deleted_count, _ = queryset.delete()
        self.message_user(request, f"Successfully deleted {deleted_count} courses.")

    force_delete_selected.short_description = "FORCE Delete selected courses (Bypasses confirmation checks)"

    # Optional: Override default delete action to ensure transaction safety
    def delete_queryset(self, request, queryset):
        """Overrides the default delete action to use a transaction for safety."""
        # Note: This is mainly used by the default 'Delete selected objects' action
        with transaction.atomic():
            queryset.delete()


# 3. Define Review Admin Configuration
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('resource', 'user', 'rating', 'date_reviewed')
    list_filter = ('rating', 'date_reviewed')
    search_fields = ('resource__title', 'user__username', 'comment')


# 4. Define Enrollment Admin Configuration
@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'enrolled_at', 'is_completed')
    list_filter = ('enrolled_at', 'is_completed')
    search_fields = ('student__username', 'course__title')


# 5. Define ResourceCompletion Admin Configuration
@admin.register(ResourceCompletion)
class ResourceCompletionAdmin(admin.ModelAdmin):
    list_display = ('student', 'resource', 'date_completed')
    search_fields = ('student__username', 'resource__title')