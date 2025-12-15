from django import forms
from django.forms.formsets import BaseFormSet
import json

from .models import Resource, ResourceTag, Review, Course  # IMPORTANT: Course model import added


# Define a base form class for the embedded ResourceTag
# Using forms.Form (NOT ModelForm) and manually defining fields
class BaseResourceTagForm(forms.Form):
    # Manually define the fields that exist on ResourceTag model
    name = forms.CharField(max_length=50, help_text="e.g., Python, Data Science, Video, Beginner")
    value = forms.CharField(max_length=100, help_text="Specific tag value, e.g., 'Web Design' or 'Intermediate'")


# Formset for handling multiple tags submitted with a single resource
ResourceTagFormSet = forms.formset_factory(
    form=BaseResourceTagForm,
    formset=BaseFormSet,
    extra=3,
    can_delete=True
)


class ResourceSubmissionForm(forms.ModelForm):
    """
    Form for submitting a new Resource.
    """

    external_url = forms.URLField(
        label='Link to Resource (URL)',
        max_length=2000,
        help_text="Provide a link to the article, video, or external course."
    )

    class Meta:
        model = Resource
        fields = ['title', 'description', 'external_url', 'dynamic_metadata']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'dynamic_metadata': forms.Textarea(
                attrs={'rows': 3, 'placeholder': 'Optional JSON data, e.g., {"ISBN": "123", "video_length": "45m"}'}),
        }

    # Override the cleaning method for the JSONField (dynamic_metadata)
    def clean_dynamic_metadata(self):
        """
        Ensures the JSONField input string is converted to a Python dictionary
        before Djongo attempts to validate the type, preventing the ValueError.
        """
        data = self.cleaned_data.get('dynamic_metadata')
        if not data:
            return {}

        if isinstance(data, dict):
            return data

        try:
            return json.loads(data)
        except json.JSONDecodeError:
            raise forms.ValidationError(
                "Invalid JSON format. Please use valid dictionary syntax (e.g., {'key': 'value'})."
            )
        except TypeError:
            return data


# Form for submitting a review/rating
class ReviewForm(forms.ModelForm):
    """
    Form for submitting a rating and comment for a resource.
    """

    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Optional thoughts on the resource quality...'}),
        }


# --- NEW: Course Creation Form ---
class CourseCreationForm(forms.ModelForm):
    """
    Form for Instructors to create a new Course (learning path).
    The 'resources' field is customized to be a MultipleChoiceField of existing Resources.
    """
    # The ArrayReferenceField needs a custom ManyToMany-like input for resource IDs.
    # We use ModelMultipleChoiceField to select resources.
    resources = forms.ModelMultipleChoiceField(
        queryset=Resource.objects.all().order_by('title'),
        widget=forms.CheckboxSelectMultiple,
        label="Select Resources (Order them below)"
    )

    class Meta:
        model = Course
        # We exclude 'instructor' and 'created_at' as they are set automatically in the view.
        fields = ['title', 'summary', 'resources']
        widgets = {
            'summary': forms.Textarea(attrs={'rows': 5}),
        }

    # We rely on the view to extract the primary keys (pk) from the selected resources
    # and save them to the ArrayReferenceField in the correct order.