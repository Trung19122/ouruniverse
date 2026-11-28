import re

from django import forms
from django.contrib import admin

from .models import LoveLetter, Memory, MemoryPhoto, PIN_LENGTH, SiteSettings, ViewerAccount


class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = ("default_theme", "show_unlock_time")


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    form = SiteSettingsForm
    fieldsets = (
        ("Giao diện và thư", {"fields": ("default_theme", "show_unlock_time")}),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

class MemoryPhotoInline(admin.TabularInline):
    model = MemoryPhoto
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(Memory)
class MemoryAdmin(admin.ModelAdmin):
    list_display = ("title", "event_date", "album", "author", "location")
    list_filter = ("album", "author", "event_date")
    search_fields = ("title", "note", "location")
    inlines = (MemoryPhotoInline,)


class ViewerAccountForm(forms.ModelForm):
    new_pin = forms.CharField(
        label="Mật mã mới",
        required=False,
        widget=forms.PasswordInput(
            render_value=False,
            attrs={"autocomplete": "new-password", "inputmode": "numeric"},
        ),
        help_text=(
            f"Đúng {PIN_LENGTH} chữ số. Để trống nếu không muốn đổi. "
            "Đổi mật mã sẽ đăng xuất các thiết bị đang dùng tài khoản này."
        ),
    )

    class Meta:
        model = ViewerAccount
        fields = ("display_name",)

    def clean_new_pin(self):
        value = self.cleaned_data.get("new_pin", "")
        if value and not re.fullmatch(rf"\d{{{PIN_LENGTH}}}", value):
            raise forms.ValidationError(f"Mật mã phải gồm đúng {PIN_LENGTH} chữ số.")
        if value and any(
            account.check_pin(value)
            for account in ViewerAccount.objects.exclude(pk=self.instance.pk)
        ):
            raise forms.ValidationError("Mỗi tài khoản phải có một mật mã riêng.")
        return value


@admin.register(ViewerAccount)
class ViewerAccountAdmin(admin.ModelAdmin):
    form = ViewerAccountForm
    list_display = ("display_name", "pin_status")
    fields = ("slug", "display_name", "pin_status", "new_pin")
    readonly_fields = ("slug", "pin_status")

    @admin.display(description="Trạng thái mật mã")
    def pin_status(self, obj):
        return "Đã đặt" if obj and obj.has_pin else "Chưa đặt"

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        new_pin = form.cleaned_data.get("new_pin")
        if new_pin:
            obj.set_pin(new_pin)
        super().save_model(request, obj, form, change)


@admin.register(LoveLetter)
class LoveLetterAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "recipient", "mood", "opens_at", "created_at")
    list_filter = ("author", "recipient", "created_at")
    search_fields = ("title", "excerpt", "body")
    fields = (
        "author", "recipient", "mood", "salutation", "title", "excerpt",
        "body", "signature", "keepsake", "opens_at",
    )
