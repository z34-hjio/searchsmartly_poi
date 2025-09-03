from django.contrib import admin
from django.utils.html import format_html
from .models import PoI


@admin.register(PoI)
class PoIAdmin(admin.ModelAdmin):
    # Display fields in list view
    list_display = [
        'internal_id',
        'name',
        'external_id',
        'category',
        'avg_rating_display',
        'source_file',
        'created_at',
    ]

    # Add search functionality
    search_fields = ['internal_id', 'external_id', 'name']

    # Add category filter
    list_filter = ['category', 'source_file', 'created_at']

    # Fields to show in detail view
    fields = [
        'external_id',
        'name',
        'category',
        'latitude',
        'longitude',
        'avg_rating',
        'ratings_json',
        'description',
        'source_file',
    ]

    # Make some fields read-only
    readonly_fields = ['avg_rating', 'created_at', 'updated_at']

    def avg_rating_display(self, obj):
        """Display average rating with formatting"""
        if obj.avg_rating is not None:
            formatted = f"{float(obj.avg_rating):.2f}"
            return format_html(
                '<span style="color: #28a745; font-weight: bold;">{}</span>',
                formatted,
            )
        return '-'

    avg_rating_display.short_description = 'Avg. Rating'

    # Customize the changelist view
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['title'] = 'Points of Interest Management'
        return super().changelist_view(request, extra_context)
