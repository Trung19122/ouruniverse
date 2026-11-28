from datetime import date

from django.utils import timezone

from .models import SiteSettings

RELATIONSHIP_START_DATE = date(2026, 9, 20)


def site(request):
    """Theme mặc định cho thiết bị chưa từng chọn theme (đặt trong trang quản trị)."""
    theme = (
        SiteSettings.objects.filter(pk=1).values_list("default_theme", flat=True).first()
        or "soft"
    )
    elapsed_days = (timezone.localdate() - RELATIONSHIP_START_DATE).days
    return {
        "default_theme": theme,
        "relationship_day": max(elapsed_days, 1),
    }
