from getpass import getpass

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from students.models import (
    AccountAlreadyExists,
    admin_exists,
    create_admin,
    student_exists,
)
from students.password_validation import validate_account_password


class Command(BaseCommand):
    help = "Create an administrator account in MongoDB."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--email", required=True)
        parser.add_argument("--name", required=True)

    def handle(self, *args, **options):
        username = options["username"].strip()
        email = options["email"].strip().lower()
        name = options["name"].strip()
        try:
            validate_email(email)
        except ValidationError as exc:
            raise CommandError("Enter a valid email address.") from exc

        password = getpass("Password: ")
        confirmation = getpass("Password (again): ")
        if password != confirmation:
            raise CommandError("The passwords did not match.")

        try:
            validate_account_password(password, username, name, email)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc

        if (
            admin_exists(username=username)
            or admin_exists(email=email)
            or student_exists(username=username)
            or student_exists(email=email)
        ):
            raise CommandError("An account already uses that username or email.")

        try:
            create_admin(
                username,
                name,
                email,
                password,
                is_superuser=True,
            )
        except AccountAlreadyExists as exc:
            raise CommandError("An account already uses that username or email.") from exc
        self.stdout.write(self.style.SUCCESS(f"Administrator '{username}' created."))
