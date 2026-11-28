"""Quyền truy cập của người xem: phiên đăng nhập bằng mật mã chung + giới hạn nhập sai."""
import hashlib
from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.cache import never_cache

from .models import AccessAttempt, SiteSettings, ViewerAccount

SESSION_KEY = "viewer_access_version"
ACCOUNT_SESSION_KEY = "viewer_account_id"
ACCOUNT_PIN_VERSION_KEY = "viewer_account_pin_version"


# ---- Nhận diện thiết bị (chỉ để đếm số lần sai) ----
def client_ip(request):
    if getattr(settings, "GATE_TRUST_PROXY", False):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            # Giá trị cuối là địa chỉ mà proxy tin cậy của mình đã ghi nhận.
            return forwarded.split(",")[-1].strip()
    return request.META.get("REMOTE_ADDR", "")


def client_key(request):
    raw = f"{settings.SECRET_KEY}:{client_ip(request)}".encode()
    return hashlib.sha256(raw).hexdigest()


# ---- Giới hạn nhập sai ----
def lock_remaining(key):
    """Số giây còn bị khóa (0 nếu không bị khóa)."""
    attempt = AccessAttempt.objects.filter(client_key=key).first()
    if attempt and attempt.locked_until and attempt.locked_until > timezone.now():
        return max(int((attempt.locked_until - timezone.now()).total_seconds()), 1)
    return 0


def register_failure(key):
    now = timezone.now()
    window = timedelta(minutes=settings.GATE_FAILURE_WINDOW_MINUTES)
    attempt, _ = AccessAttempt.objects.get_or_create(client_key=key)

    if attempt.first_failure_at is None or now - attempt.first_failure_at > window:
        attempt.failures = 0
        attempt.first_failure_at = now
    attempt.failures += 1

    if attempt.failures >= settings.GATE_MAX_FAILURES:
        attempt.locked_until = now + timedelta(minutes=settings.GATE_LOCK_MINUTES)
        attempt.failures = 0
        attempt.first_failure_at = None
    attempt.save()


def clear_failures(key):
    AccessAttempt.objects.filter(client_key=key).delete()


# ---- Phiên của người xem ----
def grant_access(request, site, account):
    request.session.cycle_key()
    request.session[SESSION_KEY] = site.access_version
    request.session[ACCOUNT_SESSION_KEY] = account.pk
    request.session[ACCOUNT_PIN_VERSION_KEY] = account.pin_version
    request.session.set_expiry(timedelta(days=settings.VIEWER_SESSION_DAYS))


def has_viewer_access(request):
    return current_viewer_account(request) is not None


def current_viewer_account(request):
    version = request.session.get(SESSION_KEY)
    account_id = request.session.get(ACCOUNT_SESSION_KEY)
    if version is None or account_id is None:
        return None
    if version != SiteSettings.load().access_version:
        return None
    account = ViewerAccount.objects.filter(pk=account_id).first()
    if (
        account is None
        or not account.has_pin
        or request.session.get(ACCOUNT_PIN_VERSION_KEY) != account.pin_version
    ):
        return None
    return account


def viewer_required(view):
    """Chặn trang nếu chưa nhập đúng mật mã; không cho trình duyệt cache trang riêng tư."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not has_viewer_access(request):
            return redirect("memories:gate")
        return view(request, *args, **kwargs)
    return never_cache(wrapper)
