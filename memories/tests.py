from io import BytesIO
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.test.utils import override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from pillow_heif import from_pillow

from .admin import ViewerAccountForm
from .access import ACCOUNT_PIN_VERSION_KEY, ACCOUNT_SESSION_KEY, SESSION_KEY
from .models import LoveLetter, Memory, MemoryPhoto, SiteSettings, ViewerAccount


def log_in_client(client, slug="trung"):
    site = SiteSettings.load()
    account = ViewerAccount.objects.get(slug=slug)
    if not account.has_pin:
        account.set_pin("73194620")
        account.save(update_fields=("pin_hash", "pin_version"))
    session = client.session
    session[SESSION_KEY] = site.access_version
    session[ACCOUNT_SESSION_KEY] = account.pk
    session[ACCOUNT_PIN_VERSION_KEY] = account.pin_version
    session.save()
    return account


class HomeViewTests(TestCase):
    def test_home_redirects_without_viewer_access(self):
        response = self.client.get("/home/")

        self.assertRedirects(response, "/unlock/")

    def test_home_renders_for_viewer_with_access(self):
        log_in_client(self.client)

        response = self.client.get("/home/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "memories/home.html")
        self.assertContains(response, "Thư từ người ấy")
        self.assertContains(response, "Chưa có lá thư nào từ Avani")

    @patch("memories.context_processors.timezone.localdate", return_value=date(2026, 10, 27))
    def test_relationship_day_is_shown_on_home_and_memories(self, _localdate):
        log_in_client(self.client)

        home_response = self.client.get(reverse("memories:home"))
        memories_response = self.client.get(reverse("memories:our_memories"))

        self.assertContains(home_response, "Ngày thứ 37 bên nhau")
        self.assertContains(memories_response, "Ngày thứ 37 bên nhau")

    def test_home_only_shows_letters_received_by_logged_in_viewer(self):
        trung = ViewerAccount.objects.get(slug="trung")
        avani = ViewerAccount.objects.get(slug="avani")
        LoveLetter.objects.create(
            author=avani,
            recipient=trung,
            title="Thư gửi Trung",
            excerpt="Lời nhắn dành cho Trung",
            body="Nội dung thư gửi Trung.",
        )
        LoveLetter.objects.create(
            author=trung,
            recipient=avani,
            title="Thư gửi Avani",
            excerpt="Lời nhắn dành cho Avani",
            body="Nội dung thư gửi Avani.",
        )

        log_in_client(self.client, "trung")
        trung_response = self.client.get("/home/")
        self.assertContains(trung_response, "Thư gửi Trung")
        self.assertContains(trung_response, "Nội dung thư gửi Trung.")
        self.assertNotContains(trung_response, "Thư gửi Avani")
        self.assertNotContains(trung_response, "Nội dung thư gửi Avani.")

        log_in_client(self.client, "avani")
        avani_response = self.client.get("/home/")
        self.assertContains(avani_response, "Thư gửi Avani")
        self.assertContains(avani_response, "Nội dung thư gửi Avani.")
        self.assertNotContains(avani_response, "Thư gửi Trung")
        self.assertNotContains(avani_response, "Nội dung thư gửi Trung.")

    def test_letter_cannot_be_sent_to_its_author(self):
        trung = ViewerAccount.objects.get(slug="trung")
        self_sent_letter = LoveLetter(
            author=trung,
            recipient=trung,
            title="Thư tự gửi",
            excerpt="Không hiển thị",
            body="Nội dung",
        )

        with self.assertRaises(ValidationError):
            self_sent_letter.full_clean()


class WriteLetterViewTests(TestCase):
    def test_write_letter_requires_viewer_access(self):
        response = self.client.get(reverse("memories:write_letter"))

        self.assertRedirects(response, reverse("memories:gate"))

    def test_write_letter_form_shows_the_other_account_as_recipient(self):
        log_in_client(self.client, "trung")

        response = self.client.get(reverse("memories:write_letter"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "memories/write_letter.html")
        self.assertContains(response, "Gửi tới:")
        self.assertContains(response, "Avani")

    def test_sending_a_letter_assigns_author_and_recipient_from_session(self):
        log_in_client(self.client, "trung")

        response = self.client.post(reverse("memories:write_letter"), {
            "salutation": "Gửi Avani,",
            "title": "Một lời thương",
            "body": "Mong hôm nay của em thật dịu dàng.",
            "signature": "Trung",
        })

        self.assertRedirects(response, reverse("memories:home"))
        letter = LoveLetter.objects.get(title="Một lời thương")
        self.assertEqual(letter.author.slug, "trung")
        self.assertEqual(letter.recipient.slug, "avani")
        self.assertEqual(letter.mood, "miss_you")
        self.assertEqual(letter.excerpt, letter.body)

    def test_scheduled_letter_is_hidden_until_its_open_time(self):
        log_in_client(self.client, "trung")
        opens_at = timezone.localtime(
            timezone.now() + timedelta(days=1)
        ).strftime("%Y-%m-%dT%H:%M")

        response = self.client.post(reverse("memories:write_letter"), {
            "mood": "sweet",
            "salutation": "Gửi Avani,",
            "title": "Hẹn em ngày mai",
            "body": "Lá thư này sẽ tới đúng lúc.",
            "signature": "Trung",
            "schedule_for_later": "on",
            "opens_at": opens_at,
        })

        self.assertRedirects(response, reverse("memories:home"))
        letter = LoveLetter.objects.get(title="Hẹn em ngày mai")
        self.assertIsNotNone(letter.opens_at)
        log_in_client(self.client, "avani")
        response = self.client.get(reverse("memories:home"))
        self.assertNotContains(response, "Hẹn em ngày mai")
        letter.opens_at = timezone.now() - timedelta(seconds=1)
        letter.save(update_fields=("opens_at",))
        response = self.client.get(reverse("memories:home"))
        self.assertContains(response, "Hẹn em ngày mai")

    def test_scheduled_letter_requires_a_future_open_time(self):
        log_in_client(self.client, "trung")

        response = self.client.post(reverse("memories:write_letter"), {
            "mood": "miss_you",
            "salutation": "Gửi Avani,",
            "title": "Thư hẹn giờ",
            "body": "Nội dung.",
            "signature": "Trung",
            "schedule_for_later": "on",
            "opens_at": timezone.localtime(
                timezone.now() - timedelta(days=1)
            ).strftime("%Y-%m-%dT%H:%M"),
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Thời điểm mở thư phải ở trong tương lai.")
        self.assertFalse(LoveLetter.objects.filter(title="Thư hẹn giờ").exists())


class OurMemoriesViewTests(TestCase):
    def setUp(self):
        self.media_dir = TemporaryDirectory()
        self.media_settings = override_settings(MEDIA_ROOT=Path(self.media_dir.name))
        self.media_settings.enable()

    def tearDown(self):
        self.media_settings.disable()
        self.media_dir.cleanup()

    def test_memories_redirects_without_viewer_access(self):
        response = self.client.get("/memories/")

        self.assertRedirects(response, "/unlock/")

    def test_memories_renders_for_viewer_with_access(self):
        log_in_client(self.client)

        response = self.client.get("/memories/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "memories/our_memories.html")
        self.assertContains(response, "Khoảnh khắc ngẫu hứng")
        self.assertNotContains(response, "memory-albums")

    def test_collection_appears_after_adding_memory_with_new_collection_name(self):
        log_in_client(self.client)

        response = self.client.post(reverse("memories:add_memory"), {
            "title": "Bình minh bên nhau",
            "album": "Bình minh Đà Lạt",
            "note": "",
            "event_date": "2026-10-22",
            "location": "",
            "photos": [MemoryUploadViewTests.make_image()],
        })

        self.assertRedirects(response, reverse("memories:our_memories"))
        gallery_response = self.client.get(reverse("memories:our_memories"))
        self.assertContains(gallery_response, "Bình minh Đà Lạt")
        self.assertContains(gallery_response, "1 ảnh đã lưu")



class MemoryUploadViewTests(TestCase):
    def setUp(self):
        self.media_dir = TemporaryDirectory()
        self.media_settings = override_settings(MEDIA_ROOT=Path(self.media_dir.name))
        self.media_settings.enable()

    def tearDown(self):
        self.media_settings.disable()
        self.media_dir.cleanup()

    def grant_viewer_access(self):
        return log_in_client(self.client)

    @staticmethod
    def make_image():
        image = Image.new("RGB", (32, 24), color="pink")
        output = BytesIO()
        image.save(output, format="PNG")
        return SimpleUploadedFile(
            "memory.png",
            output.getvalue(),
            content_type="image/png",
        )

    @staticmethod
    def make_heic_image():
        output = BytesIO()
        from_pillow(Image.new("RGB", (32, 24), color="pink")).save(output)
        return SimpleUploadedFile(
            "memory.heic",
            output.getvalue(),
            content_type="image/heic",
        )

    def test_add_memory_redirects_without_viewer_access(self):
        response = self.client.get(reverse("memories:add_memory"))

        self.assertRedirects(response, reverse("memories:gate"))

    def test_viewer_can_upload_and_view_private_photo(self):
        self.grant_viewer_access()

        response = self.client.post(reverse("memories:add_memory"), {
            "title": "Một buổi chiều bên nhau",
            "album": "coffee",
            "note": "Cùng nhau uống cà phê ♡",
            "event_date": "2026-10-22",
            "location": "Sài Gòn",
            "photos": [self.make_image(), self.make_image()],
        })

        self.assertRedirects(response, reverse("memories:our_memories"))
        memory = Memory.objects.get(title="Một buổi chiều bên nhau")
        self.assertEqual(memory.author.slug, "trung")
        photos = list(MemoryPhoto.objects.filter(memory=memory))
        self.assertEqual(len(photos), 2)
        photo = photos[0]
        self.assertTrue(photo.image.name.endswith(".jpg"))

        gallery_response = self.client.get(reverse("memories:our_memories"))
        self.assertContains(gallery_response, "Một buổi chiều bên nhau")
        self.assertContains(gallery_response, "Của Trung")
        self.assertContains(gallery_response, "2 ảnh")
        self.assertGreaterEqual(gallery_response.content.count(b"/memories/photo/"), 4)

        protected_response = self.client.get(reverse("memories:memory_photo", args=[photo.pk]))
        self.assertEqual(protected_response.status_code, 200)
        self.assertEqual(protected_response["Content-Type"], "image/jpeg")
        self.assertEqual(b"".join(protected_response.streaming_content)[:2], b"\xff\xd8")

        private_response = Client().get(reverse("memories:memory_photo", args=[photo.pk]))
        self.assertRedirects(private_response, reverse("memories:gate"))

    def test_rejects_non_image_files(self):
        self.grant_viewer_access()

        response = self.client.post(reverse("memories:add_memory"), {
            "title": "Tệp không phải ảnh",
            "album": "coffee",
            "note": "",
            "event_date": "2026-10-22",
            "location": "",
            "photos": [SimpleUploadedFile("not-image.jpg", b"not an image", content_type="image/jpeg")],
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "không phải ảnh hợp lệ")
        self.assertEqual(Memory.objects.count(), 0)

    def test_converts_heic_upload_to_jpeg(self):
        self.grant_viewer_access()

        response = self.client.post(reverse("memories:add_memory"), {
            "title": "Ảnh từ điện thoại",
            "album": "trips",
            "note": "",
            "event_date": "2026-10-22",
            "location": "",
            "photos": [self.make_heic_image()],
        })

        self.assertRedirects(response, reverse("memories:our_memories"))
        photo = MemoryPhoto.objects.get()
        self.assertTrue(photo.image.name.endswith(".jpg"))

    def test_letter_can_include_a_private_memory_photo(self):
        author = self.grant_viewer_access()
        memory = Memory.objects.create(
            title="Kỷ niệm đính kèm",
            album="coffee",
            author=author,
            event_date="2026-10-22",
        )
        photo = MemoryPhoto(memory=memory)
        photo.image.save("keepsake.png", self.make_image(), save=True)
        letter = LoveLetter.objects.create(
            author=author,
            recipient=ViewerAccount.objects.get(slug="avani"),
            title="Nhớ hôm ấy",
            excerpt="Mình đã có một ngày thật đẹp.",
            body="Mình đã có một ngày thật đẹp.",
            keepsake=photo,
        )

        log_in_client(self.client, "avani")
        home_response = self.client.get(reverse("memories:home"))
        self.assertContains(home_response, "Kỷ niệm đính kèm")
        self.assertContains(home_response, reverse("memories:memory_photo", args=[photo.pk]))

    def test_letter_can_include_a_private_photo_uploaded_from_a_device(self):
        self.grant_viewer_access()

        response = self.client.post(reverse("memories:write_letter"), {
            "mood": "memory",
            "salutation": "Gửi Avani,",
            "title": "Bức ảnh của chúng mình",
            "body": "Mình muốn gửi em tấm ảnh này.",
            "signature": "Trung",
            "attachment": self.make_image(),
        })

        self.assertRedirects(response, reverse("memories:home"))
        letter = LoveLetter.objects.get(title="Bức ảnh của chúng mình")
        self.assertTrue(letter.attachment.name.startswith("letters/"))
        self.assertTrue(letter.attachment.name.endswith(".jpg"))

        log_in_client(self.client, "avani")
        home_response = self.client.get(reverse("memories:home"))
        attachment_url = reverse("memories:letter_attachment", args=[letter.pk])
        self.assertContains(home_response, attachment_url)
        self.assertContains(
            home_response,
            f'<img class="home-dialog__keepsake" src="{attachment_url}" alt="Ảnh đính kèm trong thư">',
        )

        attachment_response = self.client.get(attachment_url)
        self.assertEqual(attachment_response.status_code, 200)
        self.assertEqual(attachment_response["Content-Type"], "image/jpeg")
        self.assertEqual(b"".join(attachment_response.streaming_content)[:2], b"\xff\xd8")

        private_response = Client().get(attachment_url)
        self.assertRedirects(private_response, reverse("memories:gate"))

    def test_letter_rejects_an_invalid_uploaded_attachment(self):
        self.grant_viewer_access()

        response = self.client.post(reverse("memories:write_letter"), {
            "mood": "memory",
            "salutation": "Gửi Avani,",
            "title": "Tệp đính kèm lỗi",
            "body": "Nội dung.",
            "signature": "Trung",
            "attachment": SimpleUploadedFile(
                "not-an-image.jpg",
                b"not an image",
                content_type="image/jpeg",
            ),
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "không phải ảnh hợp lệ")
        self.assertFalse(LoveLetter.objects.filter(title="Tệp đính kèm lỗi").exists())

    def test_scheduled_letter_attachment_is_hidden_until_the_letter_opens(self):
        author = self.grant_viewer_access()
        letter = LoveLetter(
            author=author,
            recipient=ViewerAccount.objects.get(slug="avani"),
            title="Ảnh sẽ mở sau",
            excerpt="",
            body="Nội dung.",
            opens_at=timezone.now() + timedelta(days=1),
        )
        letter.attachment.save("scheduled.png", self.make_image(), save=True)
        attachment_url = reverse("memories:letter_attachment", args=[letter.pk])

        log_in_client(self.client, "avani")

        response = self.client.get(attachment_url)

        self.assertEqual(response.status_code, 404)

    def test_memory_author_is_the_logged_in_account(self):
        self.grant_viewer_access()
        avani = ViewerAccount.objects.get(slug="avani")
        avani.set_pin("28460517")
        avani.save(update_fields=("pin_hash", "pin_version"))
        log_in_client(self.client, "avani")

        response = self.client.post(reverse("memories:add_memory"), {
            "title": "Kỷ niệm của Avani",
            "album": "sweet",
            "note": "",
            "event_date": "2026-10-22",
            "location": "",
            "photos": [self.make_image()],
        })

        self.assertRedirects(response, reverse("memories:our_memories"))
        self.assertEqual(Memory.objects.get().author.slug, "avani")


class ViewerAccountTests(TestCase):
    def setUp(self):
        self.trung = ViewerAccount.objects.get(slug="trung")
        self.avani = ViewerAccount.objects.get(slug="avani")
        self.trung.set_pin("73194620")
        self.trung.save(update_fields=("pin_hash", "pin_version"))
        self.avani.set_pin("28460517")
        self.avani.save(update_fields=("pin_hash", "pin_version"))

    def test_each_pin_logs_into_its_own_account(self):
        for pin, expected_account in (
            ("73194620", self.trung),
            ("28460517", self.avani),
        ):
            client = Client()
            response = client.post(reverse("memories:gate"), {"pin": pin})

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["account_name"], expected_account.display_name)

            home_response = client.get(reverse("memories:home"))
            self.assertEqual(home_response.status_code, 200)

    def test_same_pin_cannot_be_assigned_to_both_accounts(self):
        self.assertFalse(self.avani.check_pin("73194620"))

    def test_changing_pin_invalidates_only_that_account_session(self):
        trung_client = Client()
        avani_client = Client()
        log_in_client(trung_client, "trung")
        log_in_client(avani_client, "avani")

        self.trung.set_pin("51973486")
        self.trung.save(update_fields=("pin_hash", "pin_version"))

        self.assertRedirects(
            trung_client.get(reverse("memories:home")),
            reverse("memories:gate"),
        )
        self.assertEqual(avani_client.get(reverse("memories:home")).status_code, 200)

    def test_gate_rejects_unset_or_wrong_pin(self):
        response = Client().post(reverse("memories:gate"), {"pin": "00000000"})

        self.assertEqual(response.status_code, 403)
        self.assertFalse(response.json()["ok"])

    def test_admin_rejects_duplicate_account_pin(self):
        form = ViewerAccountForm(
            data={"display_name": self.avani.display_name, "new_pin": "73194620"},
            instance=self.avani,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("Mỗi tài khoản phải có một mật mã riêng.", form.errors["new_pin"])

    def test_account_pin_is_stored_only_as_a_hash(self):
        self.assertNotEqual(self.trung.pin_hash, "73194620")
        self.assertTrue(self.trung.check_pin("73194620"))
