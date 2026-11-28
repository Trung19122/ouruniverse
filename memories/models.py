from django.contrib.auth.hashers import check_password, make_password
from django.db import models
from django.utils import timezone

# Mật mã của người xem là ngày dạng DDMMYYYY, nên cố định 8 chữ số.
PIN_LENGTH = 8
class SiteSettings(models.Model):
    """Cấu hình chung của website. Chỉ có đúng 1 dòng (pk=1)."""

    THEME_CHOICES = [("soft", "Soft Romance"), ("dark", "Dark Romance")]

    default_theme = models.CharField(
        "Giao diện mặc định cho thiết bị mới",
        max_length=10, choices=THEME_CHOICES, default="soft",
    )
    show_unlock_time = models.BooleanField(
        "Cho người xem biết thời điểm mở khóa của thư chưa tới giờ", default=False,
    )
    # Tăng để thu hồi toàn bộ phiên người xem khi cần thiết.
    access_version = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "Cài đặt website"
        verbose_name_plural = "Cài đặt website"

    def __str__(self):
        return "Cài đặt website"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

class AccessAttempt(models.Model):
    """Đếm số lần nhập sai mật mã theo từng thiết bị/IP (IP được băm, không lưu thô)."""

    client_key = models.CharField(max_length=64, unique=True)
    failures = models.PositiveSmallIntegerField(default=0)
    first_failure_at = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.client_key[:8]}… ({self.failures} lần sai)"


class ViewerAccount(models.Model):
    slug = models.SlugField(max_length=20, unique=True)
    display_name = models.CharField("Tên hiển thị", max_length=40)
    pin_hash = models.CharField(max_length=128, blank=True)
    pin_version = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ("id",)
        verbose_name = "Tài khoản người xem"
        verbose_name_plural = "Tài khoản người xem"

    def __str__(self):
        return self.display_name

    @property
    def has_pin(self):
        return bool(self.pin_hash)

    def set_pin(self, raw):
        self.pin_hash = make_password(raw)
        self.pin_version += 1

    def check_pin(self, raw):
        return bool(self.pin_hash) and check_password(raw, self.pin_hash)


class LoveLetter(models.Model):
    MOOD_CHOICES = [
        ("miss_you", "Thương nhớ ✨"),
        ("peaceful", "Bình yên 🌿"),
        ("sweet", "Ngọt ngào 🍓"),
        ("memory", "Kỷ niệm 🗝️"),
    ]

    author = models.ForeignKey(
        ViewerAccount,
        on_delete=models.PROTECT,
        related_name="written_letters",
        verbose_name="Người gửi",
    )
    recipient = models.ForeignKey(
        ViewerAccount,
        on_delete=models.PROTECT,
        related_name="received_letters",
        verbose_name="Người nhận",
    )
    title = models.CharField("Tiêu đề", max_length=120)
    excerpt = models.CharField("Đoạn xem trước", max_length=240)
    body = models.TextField("Nội dung")
    mood = models.CharField("Cảm xúc", max_length=20, choices=MOOD_CHOICES, default="miss_you")
    salutation = models.CharField("Lời mở đầu", max_length=120, blank=True)
    signature = models.CharField("Chữ ký", max_length=80, blank=True)
    keepsake = models.ForeignKey(
        "MemoryPhoto",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="love_letters",
        verbose_name="Kỷ vật đính kèm",
    )
    attachment = models.ImageField(
        "Ảnh tải lên",
        upload_to="letters/%Y/%m/",
        blank=True,
    )
    opens_at = models.DateTimeField("Thời điểm mở thư", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Lá thư tình"
        verbose_name_plural = "Lá thư tình"
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(author=models.F("recipient")),
                name="letter_author_differs_recipient",
            ),
        ]

    def __str__(self):
        return self.title


class Memory(models.Model):
    title = models.CharField("Tên kỷ niệm", max_length=100)
    album = models.CharField("Bộ sưu tập", max_length=50)
    author = models.ForeignKey(
        ViewerAccount,
        on_delete=models.PROTECT,
        related_name="memories",
        verbose_name="Người lưu",
    )
    note = models.CharField("Lời nhắn", max_length=500, blank=True)
    event_date = models.DateField("Ngày kỷ niệm", default=timezone.localdate)
    location = models.CharField("Địa điểm", max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-event_date", "-created_at")
        verbose_name = "Kỷ niệm"
        verbose_name_plural = "Kỷ niệm"

    def __str__(self):
        return self.title


class MemoryPhoto(models.Model):
    memory = models.ForeignKey(Memory, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="memories/%Y/%m/")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("id",)
        verbose_name = "Ảnh kỷ niệm"
        verbose_name_plural = "Ảnh kỷ niệm"

    def __str__(self):
        return f"Ảnh: {self.memory}"
