import os
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files import File
from django.core.files.storage import default_storage


_CLOUDINARY_REFERENCE_PREFIX = "cloudinary://"


def save_face_image(uploaded_image, generate_encoding):
    if settings.IS_VERCEL and not settings.CLOUDINARY_URL:
        raise ImproperlyConfigured(
            "CLOUDINARY_URL must be configured to store face photos on Vercel."
        )

    suffix = Path(uploaded_image.name).suffix or ".jpg"
    temp_directory = "/tmp" if settings.IS_VERCEL else None
    with tempfile.NamedTemporaryFile(
        mode="wb",
        suffix=suffix,
        dir=temp_directory,
    ) as temp_image:
        for chunk in uploaded_image.chunks():
            temp_image.write(chunk)
        temp_image.flush()

        encoding = generate_encoding(temp_image.name)
        if encoding is None:
            return None, None

        if settings.CLOUDINARY_URL:
            import cloudinary
            import cloudinary.uploader

            cloudinary.config(secure=True)
            result = cloudinary.uploader.upload(
                temp_image.name,
                folder="face-attendance",
                resource_type="image",
                type="authenticated",
                use_filename=False,
                unique_filename=True,
                overwrite=False,
            )
            image_reference = _CLOUDINARY_REFERENCE_PREFIX + result["public_id"]
        else:
            with open(temp_image.name, "rb") as image_file:
                image_reference = default_storage.save(
                    f"faces/{os.path.basename(uploaded_image.name)}",
                    File(image_file),
                )

    return image_reference, encoding.tobytes()


def delete_face_image(image_reference):
    if image_reference.startswith(_CLOUDINARY_REFERENCE_PREFIX):
        import cloudinary
        import cloudinary.uploader

        cloudinary.config(secure=True)
        result = cloudinary.uploader.destroy(
            image_reference[len(_CLOUDINARY_REFERENCE_PREFIX):],
            invalidate=True,
            resource_type="image",
            type="authenticated",
        )
        if result.get("result") not in {"ok", "not found"}:
            raise RuntimeError("Cloudinary did not confirm face image deletion.")
        return

    if not settings.IS_VERCEL:
        default_storage.delete(image_reference)
