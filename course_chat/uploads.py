from rest_framework.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

UPLOAD_SIZE = 3*1024*1024
ALLOWED_IMAGE_TYPES = {
    "image/gif":"GIF",
    "image/png": "PNG",
    "image/jpeg": "JPEG",
    "image/webp": "WEBP",
    }

def validate_image(uploaded_file):
    if uploaded_file.size > UPLOAD_SIZE:
        raise ValidationError("Image must be 3 MB or smaller")

    # Check the MIME type reported by the client.
    expected_format = ALLOWED_IMAGE_TYPES.get(uploaded_file.content_type)

    if not expected_format:
        raise ValidationError("Only GIF, PNG, JPG, JPEG and WebP images are allowed.")


    try:
        image = Image.open(uploaded_file)

        #checks the actual image format detected by Pillow from the file's contents
        if image.format != expected_format:
            raise ValidationError("The uploaded image format does not match its file type.")
        image.verify()

    except (UnidentifiedImageError, OSError):
        raise ValidationError("The uploaded file is not a valid image.") 
        
    finally:
        uploaded_file.seek(0)
