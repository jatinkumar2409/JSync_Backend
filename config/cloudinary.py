import ipaddress
import os
import socket
from urllib.parse import urlparse
from urllib.request import urlopen

import cloudinary
import cloudinary.uploader
from cloudinary.utils import cloudinary_url
from dotenv import load_dotenv
from fastapi.responses import Response

load_dotenv()

# Configuration
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True,
)


def upload_image_result(image, public_id=None, folder=None, **upload_options):
    """Upload an image and return the Cloudinary upload result."""
    options = dict(upload_options)
    if public_id is not None:
        options["public_id"] = public_id
    if folder is not None:
        options["folder"] = folder

    return cloudinary.uploader.upload(image, **options)


def upload_image(image, public_id=None, folder=None, **upload_options):
    """Upload an image and return its secure Cloudinary URL."""
    upload_result = upload_image_result(
        image, public_id=public_id, folder=folder, **upload_options
    )
    return upload_result["secure_url"]


def get_image_link(public_id, width=None, height=None, crop=None, **delivery_options):
    """Build a secure delivery URL for an uploaded Cloudinary public ID."""
    if public_id and urlparse(public_id).scheme in ("http", "https"):
        return public_id

    options = dict(delivery_options)
    options["secure"] = True
    if width is not None:
        options["width"] = width
    if height is not None:
        options["height"] = height
    if crop is not None:
        options["crop"] = crop

    image_url, _ = cloudinary_url(public_id, **options)
    return image_url


def _validate_public_image_url(image_url):
    parsed = urlparse(image_url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("image_url must be an http or https URL")

    try:
        addresses = socket.gethostbyname_ex(parsed.hostname)[2]
    except socket.gaierror as exc:
        raise ValueError("Could not resolve image_url hostname") from exc

    for address in addresses:
        if ipaddress.ip_address(address).is_private:
            raise ValueError("image_url must not resolve to a private or local address")


def fetch_image(image_url):
    """Download an image URL and return (bytes, content_type)."""
    _validate_public_image_url(image_url)
    with urlopen(image_url, timeout=30) as response:
        content_type = response.headers.get_content_type()
        if not content_type.startswith("image/"):
            raise ValueError("URL does not return an image")
        return response.read(), content_type


def serve_image(image_url):
    """Fetch an image URL and serve it as a FastAPI response."""
    image_bytes, content_type = fetch_image(image_url)
    return Response(
        content=image_bytes,
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=86400"},
    )
