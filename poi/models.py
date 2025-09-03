from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class PoI(models.Model):
    # Internal ID (auto-generated primary key)
    internal_id = models.AutoField(primary_key=True)
    
    # External ID from the source file
    external_id = models.CharField(max_length=100, unique=True)
    
    # Basic PoI information
    name = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    category = models.CharField(max_length=100)
    
    # Ratings (store as JSON or separate model - we'll use a simple approach)
    ratings_json = models.TextField(help_text="JSON array of ratings", blank=True)
    avg_rating = models.DecimalField(
        max_digits=3, 
        decimal_places=2, 
        null=True, 
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(5)]
    )
    
    # Additional fields
    description = models.TextField(blank=True)
    source_file = models.CharField(max_length=255, help_text="Source file name")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Point of Interest"
        verbose_name_plural = "Points of Interest"
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.external_id})"
    
    def calculate_avg_rating(self):
        """Calculate average rating from ratings_json"""
        import json
        if self.ratings_json:
            try:
                ratings = json.loads(self.ratings_json)
                if ratings:
                    return sum(ratings) / len(ratings)
            except (json.JSONDecodeError, TypeError):
                pass
        return None
    
    def save(self, *args, **kwargs):
        # Auto-calculate average rating before saving
        if not self.avg_rating:
            self.avg_rating = self.calculate_avg_rating()
        super().save(*args, **kwargs)