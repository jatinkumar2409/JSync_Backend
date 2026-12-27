from io import BytesIO

from config.cloudinary import get_image_link, upload_image_result
from domain.repos.ImageRepository import ImageRepository


class ImageRepositoryImpl(ImageRepository):
    async def upload_image(
        self, image: bytearray, public_id: str = None, folder: str = None
    ) -> str:
        if not isinstance(image, (bytes, bytearray, memoryview)):
            raise TypeError("image must be bytes, bytearray, or memoryview")
        if not image:
            raise ValueError("image cannot be empty")

        upload_result = upload_image_result(
            BytesIO(bytes(image)),
            public_id=public_id,
            folder=folder,
        )
        uploaded_public_id = upload_result["public_id"]
        return get_image_link(
            uploaded_public_id,
            width=360,
            height=360,
            crop="fill",
            gravity="auto",
            fetch_format="auto",
            quality="auto",
        )
