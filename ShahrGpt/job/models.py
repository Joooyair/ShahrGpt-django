from django.db import models

class Job(models.Model):
    occupation = models.CharField(max_length=225)
    description = models.TextField()
    is_active = models.BooleanField(default=True)