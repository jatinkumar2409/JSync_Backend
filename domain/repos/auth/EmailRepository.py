from abc import ABC, abstractmethod


class EmailRepository(ABC):
    @abstractmethod
    async def send_verification_mail(self, to_email: str, token: str):
        pass

    @abstractmethod
    async def change_password_mail(self, to_email: str, token: str):
        pass

    @abstractmethod
    async def change_room_password_mail(self, to_email: str, token: str):
        pass
