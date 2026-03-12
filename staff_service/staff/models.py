from django.db import models
from django.contrib.auth.hashers import make_password, check_password


class Staff(models.Model):
    ROLE_CHOICES = [
        ('staff', 'Staff'),
        ('manager', 'Manager'),
    ]
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='staff')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def set_password(self, raw_password):
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password):
        return check_password(raw_password, self.password_hash)

    def __str__(self):
        return f"{self.name} ({self.role})"

    class Meta:
        ordering = ['name']
