import asyncio
from collections.abc import Mapping, Sequence
from typing import Any, Optional

from config.firebase import initialize_firebase
from data.impls.auth.FcmTokenRepositoryImpl import FcmTokenRepositoryImpl


TITLE_TEMPLATE = ""
DESCRIPTION_TEMPLATE = ""


class NotificationService:
    def __init__(self, fcm_token_repo: Optional[Any] = None):
        self.fcm_token_repo = fcm_token_repo or FcmTokenRepositoryImpl()
        self._firebase_app = None

    def _initialize_firebase(self):
        if self._firebase_app is not None:
            return self._firebase_app
        self._firebase_app = initialize_firebase()
        return self._firebase_app

    async def send_notification_to_users(
        self,
        user_ids: Sequence[str],
        title: str,
        description: str,
        data: Optional[Mapping[str, Any]] = None,
    ) -> dict[str, int]:
        if not user_ids:
            return {"success": 0, "failure": 0}

        self._initialize_firebase()

        recipients = []
        for user_id in dict.fromkeys(user_ids):
            user_tokens = await self.fcm_token_repo.get_user_fcm_tokens(user_id)
            recipients.extend(
                (user_id, token) for token in user_tokens if token
            )

        if not recipients:
            return {"success": 0, "failure": 0}

        from firebase_admin import messaging

        base_data = {str(key): str(value) for key, value in (data or {}).items()}
        loop = asyncio.get_running_loop()

        def send(user_id: str, token: str) -> bool:
            message_data = {
                **base_data,
                "title": title,
                "description": description,
                "userId": user_id,
            }
            message = messaging.Message(
                token=token,
                data=message_data,
                android=messaging.AndroidConfig(priority="high"),
            )
            messaging.send(message)
            return True

        results = await asyncio.gather(
            *(
                loop.run_in_executor(None, send, user_id, token)
                for user_id, token in recipients
            ),
            return_exceptions=True,
        )
        success = sum(result is True for result in results)
        return {"success": success, "failure": len(results) - success}

    async def send_notification_to_user(
        self,
        user_id: str,
        title: str,
        description: str,
        data: Optional[Mapping[str, Any]] = None,
    ) -> dict[str, int]:
        return await self.send_notification_to_users(
            user_ids=[user_id],
            title=title,
            description=description,
            data=data,
        )


notification_service = NotificationService()


async def send_notification_to_users(
    user_ids: Sequence[str],
    title: str,
    description: str,
    data: Optional[Mapping[str, Any]] = None,
) -> dict[str, int]:
    return await notification_service.send_notification_to_users(
        user_ids=user_ids,
        title=title,
        description=description,
        data=data,
    )


async def send_notification_to_user(
    user_id: str,
    title: str,
    description: str,
    data: Optional[Mapping[str, Any]] = None,
) -> dict[str, int]:
    return await notification_service.send_notification_to_user(
        user_id=user_id,
        title=title,
        description=description,
        data=data,
    )