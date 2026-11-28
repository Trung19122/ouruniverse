import getpass
import re

from django.db import transaction
from django.core.management.base import BaseCommand, CommandError

from memories.models import PIN_LENGTH, ViewerAccount


class Command(BaseCommand):
    help = f"Đặt hoặc đổi mật mã riêng cho hai tài khoản ({PIN_LENGTH} chữ số)."

    def handle(self, *args, **options):
        accounts = list(ViewerAccount.objects.order_by("id"))
        if len(accounts) != 2:
            raise CommandError("Cần có đúng hai tài khoản người xem trong cơ sở dữ liệu.")

        pins = []
        for account in accounts:
            password = getpass.getpass(
                f"Mật mã mới cho {account.display_name} ({PIN_LENGTH} chữ số): "
            )
            again = getpass.getpass("Nhập lại mật mã: ")
            if password != again:
                raise CommandError(f"Hai lần nhập mật mã của {account.display_name} không khớp.")
            if not re.fullmatch(rf"\d{{{PIN_LENGTH}}}", password):
                raise CommandError(f"Mật mã phải gồm đúng {PIN_LENGTH} chữ số.")
            pins.append(password)

        if pins[0] == pins[1]:
            raise CommandError("Hai tài khoản phải sử dụng hai mật mã khác nhau.")

        with transaction.atomic():
            for account, password in zip(accounts, pins):
                account.set_pin(password)
                account.save(update_fields=("pin_hash", "pin_version"))

        self.stdout.write(self.style.SUCCESS("Đã cập nhật mật mã riêng cho cả hai tài khoản."))
