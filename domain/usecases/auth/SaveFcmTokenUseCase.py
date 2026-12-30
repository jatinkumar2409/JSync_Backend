from data.helpers.exceptions import (
    FcmTokenConflictException,
    RepoException,
    UseCaseException,
)
from domain.repos.auth.FcmTokenRepository import FcmTokenRepository


class SaveFcmTokenUseCase:
    def __init__(self, repo: FcmTokenRepository):
        self.repo = repo

    async def execute(self, user_id: str, fcm_token: str, device_id: str):
        try:
            return await self.repo.save_fcm_token(
                user_id=user_id,
                fcm_token=fcm_token,
                device_id=device_id,
            )
        except FcmTokenConflictException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
