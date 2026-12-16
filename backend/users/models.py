from django.db import models
from django.contrib.auth.models import AbstractUser
from family.models import Family
# Create your models here.



class User(AbstractUser):

    FAMILY_ROLES = [
        
        ('father', 'Father'),
        ('mother', 'Mother'),
        ('son', 'Son'),
        ('daughter', 'Daughter'),
    ]



    family = models.ForeignKey(
        Family,
        on_delete=models.CASCADE,
        related_name='members',
        null=True,
        blank=True
    )

    family_role = models.CharField(
        max_length=20,
        choices=FAMILY_ROLES
    )
    is_family_admin = models.BooleanField(default=False)

    phone = models.CharField(
        max_length=15,
        blank=True
    )

    profile_picture = models.ImageField(
        upload_to='profile_pictures/',
        blank=True,
        null=True
    )

    def __str__(self):
        return self.username