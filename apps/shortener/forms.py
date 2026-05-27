from django import forms

from apps.shortener.models import Link


class LinkForm(forms.ModelForm):
    """Form for creating a new shortened link."""

    class Meta:
        model = Link
        fields = ["original_url"]
