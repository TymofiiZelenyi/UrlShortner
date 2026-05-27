import random
import string

from django.db import models


class Link(models.Model):
    """A shortened URL."""

    original_url = models.URLField(max_length=2000)
    short_code = models.CharField(max_length=10, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by_ip = models.GenericIPAddressField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.short_code} -> {self.original_url}"

    @staticmethod
    def generate_short_code() -> str:
        """Generate a unique random 6-character alphanumeric short code."""
        chars = string.ascii_letters + string.digits
        while True:
            code = "".join(random.choices(chars, k=6))
            if not Link.objects.filter(short_code=code).exists():
                return code

    def total_clicks(self) -> int:
        """Return total number of clicks for this link."""
        return self.clicks.count()


class Click(models.Model):
    """A recorded click on a shortened link."""

    class DeviceType(models.TextChoices):
        MOBILE = "mobile", "Mobile"
        TABLET = "tablet", "Tablet"
        DESKTOP = "desktop", "Desktop"
        BOT = "bot", "Bot"

    link = models.ForeignKey(Link, on_delete=models.CASCADE, related_name="clicks")
    clicked_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    country = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    browser = models.CharField(max_length=100, blank=True)
    device_type = models.CharField(
        max_length=10,
        choices=DeviceType.choices,
        default=DeviceType.DESKTOP,
    )
    referrer = models.URLField(max_length=2000, blank=True)

    class Meta:
        ordering = ["-clicked_at"]

    def __str__(self) -> str:
        return f"Click on {self.link.short_code} at {self.clicked_at}"
