from django.conf import settings
from django.db import models


class IdentityProgress(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, primary_key=True)
    checks = models.JSONField(default=dict)
    expires_at = models.DateTimeField(db_index=True)
