from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

UPLOAD_SIZE = 3*1024*1024
ALLOWED_CONTENT_TYPES = {"image/gif"}

def validate_gif(uploaded_file):
    if uploaded_file.size > UPLOAD_SIZE:
        raise ValidationError("GIF must be 3 MB or smaller")

    #checks the MIME type reported by the client
    if uploaded_file.content_type in ALLOWED_CONTENT_TYPES:
        raise ValidationError("Only GIF files are allowed.")

    try:
        image = Image.open(uploaded_file)

        #checks the actual image format detected by Pillow from the file's contents
        if image.format != "GIF":
            raise ValidationError("Only GIF files are allowed.")
        image.verify()

    except (UnidentifiedImageError, OSError):
        raise ValidationError("The uploaded file is not a valid image.") 
        
    finally:
        uploaded_file.seek(0)
  
 

    


