from io import BytesIO
from uuid import uuid4

from django import forms
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import models
from PIL import Image, ImageOps


class PictureInput(forms.ClearableFileInput):
    template_name = "courses/partials/picture_input.html"


class PictureUpload(forms.ImageField):
    widget = PictureInput

    def to_python(self, data):
        if not data or not hasattr(data, "read"):
            return super().to_python(data)
        if data.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Максимальный размер изображения — 5 МБ.")
        try:
            with Image.open(data) as image:
                if image.format not in {"JPEG", "PNG", "WEBP"} or image.width * image.height > 16000000:
                    raise ValueError
                picture = ImageOps.exif_transpose(image).convert("RGBA")
                picture.thumbnail((1280, 960))
                buffer = BytesIO()
                picture.save(buffer, "WEBP", quality=82)
        except (OSError, ValueError, Image.DecompressionBombError):
            raise forms.ValidationError("Выберите PNG, JPEG или WebP до 16 мегапикселей.")
        return SimpleUploadedFile(uuid4().hex + ".webp", buffer.getvalue(), content_type="image/webp")


class PictureField(models.ImageField):
    def formfield(self, **kwargs):
        return super().formfield(form_class=PictureUpload, **kwargs)

