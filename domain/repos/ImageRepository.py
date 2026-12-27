from abc import ABC, abstractmethod


class ImageRepository(ABC):
    @abstractmethod
    async def upload_image(self, image: bytearray, public_id: str = None, folder: str = None) -> str:
        pass
