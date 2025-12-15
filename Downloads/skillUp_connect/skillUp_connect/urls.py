"""skillUp_connect URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings # NEW: Import settings
from django.conf.urls.static import static # NEW: Import static helper

urlpatterns = [
    # Admin Interface
    path('admin/', admin.site.urls),

    # User Authentication and Account URLs
    path('users/', include('users.urls')),

    # Catch Django's default login redirect path (needed for /accounts/profile/)
    path('accounts/', include('users.urls')),

    # Learning Hub Main Application URLs
    path('', include('learning_hub.urls')),
]

# --- Media Files Serving (Development Only) ---
# This serves files uploaded to MEDIA_ROOT during development (DEBUG=True)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)