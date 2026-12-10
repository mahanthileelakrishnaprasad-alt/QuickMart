from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    CUSTOMER, VENDOR, ADMIN = "customer", "vendor", "admin"
    role = models.CharField(max_length=10, choices=[(CUSTOMER, "Customer"), (VENDOR, "Vendor"), (ADMIN, "Admin")], default=CUSTOMER)
    def save(self, *a, **kw):
        if self.is_staff or self.is_superuser: self.role = self.ADMIN
        super().save(*a, **kw)
