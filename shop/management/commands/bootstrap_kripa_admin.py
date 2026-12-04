import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Create the first IMS admin from private deployment environment variables."

    @transaction.atomic
    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not username and not password:
            return
        if not username or not password:
            raise CommandError("Set both deployment admin variables, or remove both.")
        user_model = get_user_model()
        existing = user_model.objects.filter(username=username).first()
        if existing:
            if existing.is_superuser and existing.is_staff and existing.is_active:
                return
            raise CommandError("The deployment admin username is already in use.")
        admin = user_model(username=username, is_staff=True, is_superuser=True, is_active=True)
        try:
            validate_password(password, admin)
        except ValidationError as error:
            raise CommandError("Choose a stronger deployment admin password.") from error
        admin.set_password(password)
        admin.full_clean()
        admin.save()
        self.stdout.write(self.style.SUCCESS("Initial IMS administrator created."))
