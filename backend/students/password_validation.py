from types import SimpleNamespace

from django.contrib.auth.password_validation import validate_password


def validate_account_password(password, username, name, email):
    user = SimpleNamespace(
        username=username,
        first_name=name,
        last_name="",
        email=email,
        _meta=SimpleNamespace(
            get_field=lambda attribute: SimpleNamespace(
                verbose_name=attribute.replace("_", " ")
            )
        ),
    )
    validate_password(password, user=user)
