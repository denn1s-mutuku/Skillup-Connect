import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, Http404
from django.db import transaction
from .forms import ResourceSubmissionForm, ResourceTagFormSet, ReviewForm, CourseCreationForm
from .models import Resource, Course, ResourceTag, ResourceCompletion, Enrollment, LearningStreak, Review
from django.db.models import Count, Avg
from datetime import date, timedelta


# A view to render the main landing page
def home_view(request):
    """
    Renders the main landing page (Dashboard) for the SkillUp Connect application.
    """

    # CRITICAL FIX: Simplify the query as much as possible for Djongo
    try:
        # Simplest query attempt: Fetch all resources, and let Python handle the filtering/sorting.
        all_resources = Resource.objects.all()

        # Manually filter in Python and sort. This prevents the SQLDecodeError.
        latest_verified_resources = sorted(
            [r for r in all_resources if r.is_verified],
            key=lambda x: x.date_submitted,
            reverse=True
        )[:5]

    except Exception as e:
        print(f"Djongo general query failure in home_view: {e}")
        latest_verified_resources = []  # Ensure it's always iterable

    # Get user specific data
    user_resources = None
    enrolled_courses = None  # NEW

    if request.user.is_authenticated:
        is_instructor = hasattr(request.user, 'profile') and request.user.profile.role == 'Instructor'

        if is_instructor:
            # Instructor Metrics
            try:
                user_resources = Resource.objects.filter(contributor=request.user).order_by('-date_submitted')[:3]
            except Exception as e:
                print(f"Djongo user resource query failure: {e}")
                user_resources = []
        else:
            # Student Metrics: Fetch courses the student is enrolled in
            try:
                enrollments = Enrollment.objects.filter(student=request.user).select_related('course').order_by(
                    '-enrolled_at')[:3]
                enrolled_courses = [e.course for e in enrollments]

                # If student is not enrolled in anything, show the latest courses instead of latest resources
                if not enrolled_courses:
                    enrolled_courses = Course.objects.all().order_by('-created_at')[:3]

            except Exception as e:
                print(f"Djongo enrollment query failure: {e}")
                enrolled_courses = []

    context = {
        'title': 'SkillUp Dashboard',
        'latest_verified_resources': latest_verified_resources,
        'user_resources': user_resources,
        'enrolled_courses': enrolled_courses,  # NEW
    }
    return render(request, 'learning_hub/home.html', context)


# View to list all Resources
def resource_list_view(request):
    """
    Fetches and displays a list of all resources, ordered by submission date.
    """
    # Fetch all resources, ordering by the most recently submitted
    try:
        resources = Resource.objects.all().order_by('-date_submitted')
    except Exception as e:
        print(f"Djongo resource list failure: {e}")
        resources = Resource.objects.all()  # Fallback to unsorted list

    context = {
        'resources': resources,
        'title': 'Verified Resource Library',
        'is_list_view': True,
    }
    return render(request, 'learning_hub/resource_list.html', context)


# View to list all Courses (NEW)
def course_list_view(request):
    """
    Fetches and displays a list of all courses.
    """
    courses = Course.objects.all().order_by('-created_at')

    # FIX 1: Explicitly calculate resource count for display in template due to Djongo template issues
    for course in courses:
        try:
            # Safely get the count of resources
            course.resource_count_display = len(course.resources.all())
        except Exception:
            # Fallback if the ArrayReferenceManager access fails
            course.resource_count_display = len(getattr(course, 'resources', []))

    context = {
        'courses': courses,
        'title': 'All Learning Paths',
    }
    return render(request, 'learning_hub/course_list.html', context)


# View to display a single Course (NEW)
def course_detail_view(request, pk):
    """
    Displays the details of a single course, including all linked resources.
    """
    course = get_object_or_404(Course, pk=pk)

    is_enrolled = False
    is_student = False

    if request.user.is_authenticated:
        is_enrolled = Enrollment.objects.filter(student=request.user, course=course).exists()

        # Determine user role
        if hasattr(request.user, 'profile') and request.user.profile.role == 'Student':
            is_student = True

    # Get the detailed Resource objects referenced by the course's resource IDs (PKs)

    # 1. Get the list of PKs. Using list(course.resources.all()) is safest.
    try:
        resource_pks = list(course.resources.all())
    except Exception:
        # Fallback if manager fails completely (this is highly stable)
        resource_pks = list(getattr(course, 'resources', []))

    # 2. Prepare PKs for lookup and ensure they are valid (non-empty) strings
    pk_strings = []
    for pk in resource_pks:
        pk_str = str(pk)

        # CRITICAL FIX (Retrieval): Use a basic numeric/length check to ensure
        # we filter out titles like 'django' before hitting the database.
        if pk_str.isdigit() or len(pk_str) == 24:  # Allowing numeric or standard ObjectId length
            pk_strings.append(pk_str)

    # 3. Fetch the actual Resource objects. This is where the ValueError occurred.
    course_resources = Resource.objects.filter(pk__in=pk_strings)

    # 4. Match the resource objects back to the course's specific order
    # Dictionary keys must be strings to match the PKs we iterate over.
    ordered_resources = {str(r.pk): r for r in course_resources}

    # 5. Build the final ordered list using the original list of PKs
    final_ordered_resources = []
    for pk in pk_strings:  # Iterate over the clean list of PK strings
        if pk in ordered_resources:
            final_ordered_resources.append(ordered_resources[pk])

    context = {
        'course': course,
        'title': course.title,
        'is_enrolled': is_enrolled,
        'is_student': is_student,
        'ordered_resources': final_ordered_resources,
        # FUTURE: Pass enrollment progress data here
    }
    return render(request, 'learning_hub/course_detail.html', context)


# View to display a single Resource
def resource_detail_view(request, pk):
    """
    Displays the details of a single resource, handling 404 if not found.
    """
    resource = get_object_or_404(Resource, pk=pk)

    is_completed = False
    has_reviewed = False

    if request.user.is_authenticated:
        # Check if completed
        is_completed = ResourceCompletion.objects.filter(student=request.user, resource=resource).exists()
        # Check if reviewed
        has_reviewed = Review.objects.filter(user=request.user, resource=resource).exists()

    # Calculate average rating
    average_rating = Review.objects.filter(resource=resource).aggregate(Avg('rating'))['rating__avg']

    # Get all reviews
    reviews = Review.objects.filter(resource=resource).order_by('-date_reviewed')

    # Instantiate the review form (only needed if user hasn't reviewed yet)
    review_form = ReviewForm()

    context = {
        'resource': resource,
        'title': resource.title,
        'is_completed': is_completed,
        'has_reviewed': has_reviewed,
        'review_form': review_form,
        'average_rating': round(average_rating, 1) if average_rating else None,
        'reviews': reviews,
    }
    return render(request, 'learning_hub/resource_detail.html', context)


# NEW: View to handle Course Enrollment
@login_required
@transaction.atomic
def course_enroll_view(request, pk):
    """
    Allows a student to enroll in a Course.
    """
    if request.method != 'POST':
        return redirect('learning_hub:course_detail', pk=pk)

    course = get_object_or_404(Course, pk=pk)
    student = request.user

    # Check authorization: Only students can enroll
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'Student':
        raise Http404("Only Students are allowed to enroll in courses.")

    # Check if already enrolled
    if not Enrollment.objects.filter(student=student, course=course).exists():
        Enrollment.objects.create(student=student, course=course)

    return redirect('learning_hub:course_detail', pk=pk)  # Redirect back to the course page


# View to handle Course Creation (content remains the same)
@login_required
@transaction.atomic
def course_create_view(request):
    """
    Allows Instructors to create a new Course by selecting and ordering existing resources.
    """
    # Authorization Check
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'Instructor':
        raise Http404("Only Instructors are authorized to create new courses.")

    if request.method == 'POST':
        form = CourseCreationForm(request.POST)
        if form.is_valid():
            # 1. Save the Course object (commit=False)
            course = form.save(commit=False)
            course.instructor = request.user

            # 2. Get the list of selected resource IDs (which preserves order from the form submission)
            selected_resources = form.cleaned_data['resources']

            # CRITICAL FIX (Creation): Filter and ensure only valid PKs are saved.
            cleaned_pks = []
            for resource in selected_resources:
                pk_str = str(resource.pk)
                # Only save IDs that look like numbers or ObjectIds (long hex strings)
                if pk_str.isdigit() or len(pk_str) == 24:
                    cleaned_pks.append(pk_str)

            course.resources = cleaned_pks

            course.save()

            # Redirect to the new course's detail page
            return redirect('learning_hub:course_detail', pk=course.pk)
    else:
        form = CourseCreationForm()

    context = {
        'form': form,
        'title': 'Create New Course',
    }
    return render(request, 'learning_hub/create_course.html', context)


# View to handle Resource Review/Rating Submission (content remains the same)
@login_required
@transaction.atomic
def resource_review_view(request, pk):
    """
    Allows a user to submit a rating and comment for a resource.
    """
    if request.method != 'POST':
        return redirect('learning_hub:resource_detail', pk=pk)

    resource = get_object_or_404(Resource, pk=pk)

    # Check if the user has already reviewed this resource
    if Review.objects.filter(user=request.user, resource=resource).exists():
        return redirect('learning_hub:resource_detail', pk=pk)

    form = ReviewForm(request.POST)

    if form.is_valid():
        review = form.save(commit=False)
        review.resource = resource
        review.user = request.user
        review.save()

    return redirect('learning_hub:resource_detail', pk=resource.pk)


# View to handle marking a resource as complete (Enrollment) (content remains the same)
@login_required
@transaction.atomic
def resource_complete_view(request, pk):
    # ... (logic remains the same) ...
    if request.method != 'POST':
        return redirect('learning_hub:resource_detail', pk=pk)

    resource = get_object_or_404(Resource, pk=pk)
    student = request.user
    today = date.today()

    # 1. Create ResourceCompletion (if not already completed)
    if not ResourceCompletion.objects.filter(student=student, resource=resource).exists():
        ResourceCompletion.objects.create(student=student, resource=resource)

        # 2. Update Learning Streak (Logic remains correct)
        streak, created = LearningStreak.objects.get_or_create(user=student)
        yesterday = today - timedelta(days=1)

        if created or streak.last_completed_date is None:
            streak.current_streak = 1
            streak.last_completed_date = today
        elif streak.last_completed_date == yesterday:
            streak.current_streak += 1
            streak.last_completed_date = today
        elif streak.last_completed_date < yesterday:
            streak.current_streak = 1
            streak.last_completed_date = today

        streak.save()

    return redirect('users:profile')  # Redirect to profile to show updated stats


# View to handle Resource Verification (Instructor only) (content remains the same)
@login_required
def resource_verify_view(request, pk):
    # ... (logic remains the same) ...
    """
    Allows a user to mark a resource as verified. Restricted to Instructors.
    """
    # Authorization Check
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'Instructor':
        raise Http404("You do not have permission to verify resources.")

    if request.method == 'POST':
        resource = get_object_or_404(Resource, pk=pk)

        # Toggle the verification status
        resource.is_verified = not resource.is_verified
        resource.save()

    return redirect('learning_hub:resource_detail', pk=pk)


@login_required
@transaction.atomic
def resource_submit_view(request):
    # ... (logic remains the same) ...
    """
    Handles the submission of a new resource. RESTRICTED TO INSTRUCTORS ONLY.
    """
    # CRITICAL FIX: Restrict access to Instructors
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'Instructor':
        raise Http404("Only Instructors are authorized to submit new resources for review.")

    if request.method == 'POST':
        form = ResourceSubmissionForm(request.POST)
        tag_formset = ResourceTagFormSet(request.POST, prefix='tags')

        json_string = request.POST.get('dynamic_metadata')

        if form.is_valid() and tag_formset.is_valid():

            # 1. Save the main Resource object (first save)
            new_resource = form.save(commit=False)
            new_resource.contributor = request.user

            # JSON FIX: Assign the parsed JSON directly
            if json_string:
                try:
                    new_resource.dynamic_metadata = json.loads(json_string)
                except json.JSONDecodeError:
                    new_resource.dynamic_metadata = {}

            new_resource.save()  # First save: Saves non-Array/Embedded fields

            # 2. Process and save the tags (embedded documents)
            tags_data = []  # Stores Python dicts
            for tag_form in tag_formset:
                if tag_form.cleaned_data and not tag_form.cleaned_data.get('DELETE'):
                    # Create a simple Python dictionary.
                    tag_dict = {
                        'name': tag_form.cleaned_data['name'],
                        'value': tag_form.cleaned_data['value']
                    }
                    tags_data.append(tag_dict)

            # Manually assign the list of dictionaries (Python objects) and save the resource again
            new_resource.tags = tags_data
            new_resource.save()  # Second save: Saves ArrayField/Embedded fields

            # Redirect user after successful submission
            return redirect('learning_hub:resource_list')

    else:
        # GET request: Instantiate empty forms
        form = ResourceSubmissionForm()
        tag_formset = ResourceTagFormSet(prefix='tags')

    context = {
        'form': form,
        'tag_formset': tag_formset,
        'title': 'Submit New Resource'
    }
    return render(request, 'learning_hub/submit_resource.html', context)


# Placeholder View for Forum
def forum_placeholder_view(request):
    """
    Renders a placeholder page for the future Forum feature.
    """
    return render(request, 'learning_hub/forum_placeholder.html', {
        'title': 'Community Forum (Future)'
    })