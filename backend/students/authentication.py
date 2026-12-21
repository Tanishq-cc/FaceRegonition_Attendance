from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .models import find_admin_by_id


@dataclass(frozen=True)
class MongoAdminPrincipal:
    id: int
    username: str
    email: str
    is_staff: bool
    is_superuser: bool
    is_active: bool

    @property
    def pk(self):
        return self.id

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False


def create_access_token(admin):
    issued_at = datetime.now(timezone.utc)
    payload = {
        "user_id": admin["_id"],
        "token_type": "access",
        "iat": issued_at,
        "exp": issued_at + settings.JWT_ACCESS_TOKEN_LIFETIME,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


class MongoAdminJWTAuthentication(BaseAuthentication):
    keyword = b"bearer"

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if parts[0].lower() != self.keyword:
            return None
        if len(parts) != 2:
            raise AuthenticationFailed("Invalid authorization header.")

        try:
            payload = jwt.decode(
                parts[1].decode("utf-8"),
                settings.SECRET_KEY,
                algorithms=["HS256"],
                options={
                    "require": ["exp", "iat", "user_id", "token_type"],
                },
            )
            if payload["token_type"] != "access":
                raise AuthenticationFailed("Invalid access token.")
            admin_id = payload["user_id"]
        except (UnicodeError, jwt.InvalidTokenError, KeyError, TypeError, ValueError):
            raise AuthenticationFailed("Invalid or expired access token.")

        admin = find_admin_by_id(admin_id)
        if not admin or not admin.get("is_active", True) or not admin.get("is_staff"):
            raise AuthenticationFailed("Admin account is inactive or unavailable.")

        principal = MongoAdminPrincipal(
            id=admin["_id"],
            username=admin["username"],
            email=admin.get("email", ""),
            is_staff=admin["is_staff"],
            is_superuser=admin.get("is_superuser", False),
            is_active=admin.get("is_active", True),
        )
        return principal, payload
