from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.db import DatabaseError, transaction
from django.db.models import Count, Q
from django.core.files.storage import default_storage
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from . import access
from .forms import LoveLetterCreateForm, MemoryCreateForm
from .models import (
    PIN_LENGTH,
    LoveLetter,
    Memory,
    MemoryPhoto,
    SiteSettings,
    ViewerAccount,
)

MSG_WRONG = "Mật mã chưa đúng. Thử lại nhé."
MSG_LOCKED = "Đã thử quá nhiều lần. Đợi một lát rồi thử lại nhé."


def splash(request):
    return render(request, "memories/splash.html")


@never_cache
@require_http_methods(["GET", "POST"])
def gate(request):
    if access.has_viewer_access(request):
        return redirect("memories:home")

    if request.method == "GET":
        return render(request, "memories/gate.html", {
            "pin_length": PIN_LENGTH,
            "dots": range(PIN_LENGTH),
        })

    # POST: toàn bộ việc kiểm tra nằm ở server.
    key = access.client_key(request)

    wait = access.lock_remaining(key)
    if wait:
        return JsonResponse(
            {"ok": False, "locked": True, "retry_after": wait, "message": MSG_LOCKED},
            status=429,
        )

    site = SiteSettings.load()
    pin = request.POST.get("pin", "")
    account = next(
        (candidate for candidate in ViewerAccount.objects.all() if candidate.check_pin(pin)),
        None,
    )
    if account:
        access.clear_failures(key)
        access.grant_access(request, site, account)
        return JsonResponse({
            "ok": True,
            "next": reverse("memories:home"),
            "account_name": account.display_name,
        })

    access.register_failure(key)
    return JsonResponse({"ok": False, "message": MSG_WRONG}, status=403)


@access.viewer_required
def home(request):
    viewer = access.current_viewer_account(request)
    other_account = ViewerAccount.objects.exclude(pk=viewer.pk).first()
    received_letters = list(
        LoveLetter.objects.filter(recipient=viewer, author=other_account)
        .filter(Q(opens_at__isnull=True) | Q(opens_at__lte=timezone.now()))
        .select_related("author", "recipient", "keepsake__memory")
        .order_by("-created_at")
    )
    return render(request, "memories/home.html", {
        "viewer": viewer,
        "other_account": other_account,
        "received_letters": received_letters,
        "featured_letter": received_letters[0] if received_letters else None,
    })


@access.viewer_required
@require_http_methods(["GET", "POST"])
def write_letter(request):
    viewer = access.current_viewer_account(request)
    recipient = ViewerAccount.objects.exclude(pk=viewer.pk).first()
    if recipient is None:
        raise Http404("Chưa thiết lập tài khoản người nhận.")

    if request.method == "POST":
        form = LoveLetterCreateForm(request.POST, request.FILES)
        if form.is_valid():
            letter = form.save(commit=False)
            letter.author = viewer
            letter.recipient = recipient
            letter.excerpt = letter.body.strip()[:240]
            attachment = form.cleaned_data.get("attachment")
            if attachment:
                letter.attachment.save(attachment.name, attachment, save=False)
            attachment_path = letter.attachment.name if attachment else None
            try:
                with transaction.atomic():
                    letter.save()
            except (DatabaseError, OSError, ValueError):
                if attachment_path:
                    default_storage.delete(attachment_path)
                raise
            if letter.opens_at:
                messages.success(request, "Lá thư đã được niêm phong và sẽ mở vào thời điểm bạn đã chọn.")
            else:
                messages.success(request, f"Lá thư đã được gửi tới {recipient.display_name}.")
            return redirect("memories:home")
    else:
        form = LoveLetterCreateForm(initial={
            "salutation": f"Gửi {recipient.display_name} thân yêu,",
            "signature": viewer.display_name,
        })

    return render(request, "memories/write_letter.html", {
        "form": form,
        "viewer": viewer,
        "recipient": recipient,
        "memories": MemoryPhoto.objects.select_related("memory").order_by("-created_at"),
    })


@access.viewer_required
def our_memories(request):
    memories = (
        Memory.objects.filter(photos__isnull=False)
        .distinct()
        .select_related("author")
        .prefetch_related("photos")
        .order_by("-event_date", "-created_at")
    )
    albums = [
        {
            "label": row["album"],
            "count": row["photo_count"],
        }
        for row in (
            Memory.objects.filter(photos__isnull=False)
            .values("album")
            .annotate(photo_count=Count("photos"))
            .order_by("album")
        )
    ]
    return render(request, "memories/our_memories.html", {
        "memories": memories,
        "albums": albums,
        "viewer": access.current_viewer_account(request),
    })


@access.viewer_required
@require_http_methods(["GET", "POST"])
def add_memory(request):
    if request.method == "POST":
        form = MemoryCreateForm(request.POST, request.FILES)
    else:
        form = MemoryCreateForm(initial={"event_date": timezone.localdate()})
    if request.method == "POST" and form.is_valid():
        photos = form.cleaned_data.pop("photos")
        saved_paths = []
        try:
            with transaction.atomic():
                memory = Memory.objects.create(
                    **form.cleaned_data,
                    author=access.current_viewer_account(request),
                )
                for photo in photos:
                    memory_photo = MemoryPhoto(memory=memory)
                    memory_photo.image.save(photo.name, photo, save=False)
                    saved_paths.append(memory_photo.image.name)
                    memory_photo.save()
        except (DatabaseError, OSError, ValueError):
            for path in saved_paths:
                default_storage.delete(path)
            raise
        return redirect("memories:our_memories")

    return render(request, "memories/add_memory.html", {
        "form": form,
        "max_photos": 20,
        "viewer": access.current_viewer_account(request),
    })


@access.viewer_required
def memory_photo(request, photo_id):
    photo = get_object_or_404(MemoryPhoto, pk=photo_id)
    try:
        image = photo.image.open("rb")
    except (FileNotFoundError, OSError) as exc:
        raise Http404("Không tìm thấy ảnh kỷ niệm.") from exc
    response = FileResponse(image, content_type="image/jpeg")
    response["X-Content-Type-Options"] = "nosniff"
    return response


@access.viewer_required
def letter_attachment(request, letter_id):
    viewer = access.current_viewer_account(request)
    letter = get_object_or_404(
        LoveLetter.objects.filter(
            recipient=viewer,
            author__in=ViewerAccount.objects.exclude(pk=viewer.pk),
        ).filter(Q(opens_at__isnull=True) | Q(opens_at__lte=timezone.now())),
        pk=letter_id,
    )
    if not letter.attachment:
        raise Http404("Không tìm thấy ảnh đính kèm.")
    try:
        image = letter.attachment.open("rb")
    except (FileNotFoundError, OSError) as exc:
        raise Http404("Không tìm thấy ảnh đính kèm.") from exc
    response = FileResponse(image, content_type="image/jpeg")
    response["X-Content-Type-Options"] = "nosniff"
    return response
