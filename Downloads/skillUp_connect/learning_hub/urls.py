from django.urls import path
from . import views

# Define the app name for URL reversing
app_name = 'learning_hub'

urlpatterns = [
    # Home Page (Dashboard)
    path('', views.home_view, name='home'),

    # --- Resource Paths ---
    path('resources/', views.resource_list_view, name='resource_list'),
    path('resource/<str:pk>/', views.resource_detail_view, name='resource_detail'),
    path('submit/', views.resource_submit_view, name='submit_resource'),
    path('resource/<str:pk>/verify/', views.resource_verify_view, name='resource_verify'),
    path('resource/<str:pk>/complete/', views.resource_complete_view, name='resource_complete'),
    path('resource/<str:pk>/review/', views.resource_review_view, name='resource_review'),

    # --- Course Paths (NEW) ---
    path('courses/', views.course_list_view, name='course_list'),
    path('course/create/', views.course_create_view, name='course_create'),
    path('course/<str:pk>/', views.course_detail_view, name='course_detail'),
    path('course/<str:pk>/enroll/', views.course_enroll_view, name='course_enroll'),

    # Forum Placeholder
    path('forum/', views.forum_placeholder_view, name='forum'),
]