from django.db import models

class Job(models.Model):
    occupation = models.CharField(max_length=225, null=True, blank=True, unique=True)
    description = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)