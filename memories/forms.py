from io import BytesIO

from django import forms
from django.core.files.base import ContentFile
from django.core.exceptions import ValidationError
from django.utils import timezone
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from .models import LoveLetter, Memory, MemoryPhoto

MAX_PHOTOS_PER_MEMORY = 20
MAX_PHOTO_SIZE = 10 * 1024 * 1024
MAX_TOTAL_UPLOAD_SIZE = 40 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
MAX_IMAGE_DIMENSION = 2400
register_heif_opener()

SUPPORTED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP", "HEIF"}


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        if not data:
            if self.required:
                raise ValidationError(self.error_messages["required"], code="required")
            return []

        files = data if isinstance(data, (list, tuple)) else [data]
        if len(files) > MAX_PHOTOS_PER_MEMORY:
            raise ValidationError(
                f"Mỗi lần chỉ được tải tối đa {MAX_PHOTOS_PER_MEMORY} ảnh.",
                code="too_many_files",
            )

        cleaned_files = []
        total_size = 0
        for uploaded_file in files:
            cleaned_file = super().clean(uploaded_file, initial)
            if cleaned_file.size > MAX_PHOTO_SIZE:
                raise ValidationError(
                    "Mỗi ảnh không được vượt quá 10 MB.",
                    code="file_too_large",
                )
            total_size += cleaned_file.size
            if total_size > MAX_TOTAL_UPLOAD_SIZE:
                raise ValidationError(
                    "Tổng dung lượng ảnh trong một lần tải không được vượt quá 40 MB.",
                    code="total_too_large",
                )
            cleaned_files.append(cleaned_file)
        return cleaned_files


def normalize_image(uploaded_file):
    try:
        with Image.open(uploaded_file) as image:
            if image.format not in SUPPORTED_IMAGE_FORMATS:
                raise ValidationError(
                    "Chỉ hỗ trợ ảnh JPG, PNG, WEBP hoặc HEIC.",
                    code="unsupported_format",
                )
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValidationError(
                    "Ảnh có kích thước quá lớn. Hãy chọn ảnh nhỏ hơn.",
                    code="image_too_large",
                )
            image.verify()

        uploaded_file.seek(0)
        with Image.open(uploaded_file) as image:
            image = ImageOps.exif_transpose(image)
            if image.mode != "RGB":
                background = Image.new("RGB", image.size, "white")
                if "A" in image.getbands():
                    background.paste(image, mask=image.getchannel("A"))
                    image = background
                else:
                    image = image.convert("RGB")
            image.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION), Image.Resampling.LANCZOS)

            output = BytesIO()
            image.save(output, format="JPEG", quality=88, optimize=True)
            return ContentFile(output.getvalue(), name="memory.jpg")
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValidationError(
            "Tệp tải lên không phải ảnh hợp lệ hoặc ảnh bị lỗi.",
            code="invalid_image",
        ) from exc


class MemoryCreateForm(forms.Form):
    title = forms.CharField(
        label="Tên kỷ niệm",
        max_length=100,
        widget=forms.TextInput(attrs={
            "placeholder": "Ví dụ: Hoàng hôn Đà Lạt",
            "autocomplete": "off",
        }),
    )
    photos = MultipleImageField(
        label="Ảnh kỷ niệm",
        widget=MultipleFileInput(attrs={
            "accept": "image/jpeg,image/png,image/webp,image/heic,image/heif",
            "class": "memory-upload__input",
        }),
    )
    album = forms.CharField(
        label="Bộ sưu tập",
        max_length=50,
        widget=forms.TextInput(attrs={
            "list": "memory-album-options",
            "placeholder": "Chọn hoặc nhập tên bộ sưu tập mới",
            "autocomplete": "off",
        }),
    )
    note = forms.CharField(
        label="Lời nhắn cho kỷ niệm này",
        max_length=500,
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 4,
            "placeholder": "Viết vài dòng tâm tình, cảm xúc hay câu chuyện nhỏ của khoảnh khắc này...",
        }),
    )
    event_date = forms.DateField(
        label="Ngày kỷ niệm",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    location = forms.CharField(
        label="Địa điểm",
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "Ví dụ: Đồi Đa Phú, Đà Lạt",
            "autocomplete": "off",
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.existing_albums = (
            Memory.objects.order_by("album")
            .values_list("album", flat=True)
            .distinct()
        )

    def clean_photos(self):
        return [normalize_image(photo) for photo in self.cleaned_data["photos"]]


class LoveLetterCreateForm(forms.ModelForm):
    schedule_for_later = forms.BooleanField(
        label="Khóa thời gian",
        required=False,
    )
    opens_at = forms.DateTimeField(
        label="Ngày và giờ mở thư",
        required=False,
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M",
            attrs={"type": "datetime-local"},
        ),
    )
    attachment = forms.FileField(
        label="Ảnh từ thiết bị",
        required=False,
        widget=forms.ClearableFileInput(attrs={
            "accept": "image/*",
            "class": "keepsake-upload__input",
        }),
    )

    class Meta:
        model = LoveLetter
        fields = (
            "salutation", "title", "body", "signature",
            "attachment", "opens_at",
        )
        widgets = {
            "salutation": forms.TextInput(attrs={
                "placeholder": "Ví dụ: Gửi người thương của anh,",
                "autocomplete": "off",
            }),
            "title": forms.TextInput(attrs={
                "placeholder": "Tựa đề một giai điệu dịu êm...",
                "maxlength": 120,
                "autocomplete": "off",
            }),
            "body": forms.Textarea(attrs={
                "placeholder": "Viết những điều muốn thì thầm cùng người ấy...",
                "rows": 7,
                "maxlength": 2000,
            }),
            "signature": forms.TextInput(attrs={
                "placeholder": "Ký tên bạn...",
                "autocomplete": "off",
            }),
        }

    def clean_attachment(self):
        uploaded_file = self.cleaned_data.get("attachment")
        if uploaded_file is None:
            return None
        if uploaded_file.size > MAX_PHOTO_SIZE:
            raise ValidationError(
                "Ảnh đính kèm không được vượt quá 10 MB.",
                code="file_too_large",
            )
        return normalize_image(uploaded_file)

    def clean(self):
        cleaned_data = super().clean()
        schedule_for_later = cleaned_data.get("schedule_for_later")
        opens_at = cleaned_data.get("opens_at")
        if schedule_for_later and not opens_at:
            self.add_error("opens_at", "Hãy chọn thời điểm mở thư.")
        elif schedule_for_later and opens_at and opens_at <= timezone.now():
            self.add_error("opens_at", "Thời điểm mở thư phải ở trong tương lai.")
        elif not schedule_for_later:
            cleaned_data["opens_at"] = None
        return cleaned_data
