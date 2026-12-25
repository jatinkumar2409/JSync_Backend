from data.helpers.exceptions import RepoException, UseCaseException
from domain.repos.auth.FcmTokenRepository import FcmTokenRepository


class SaveFcmTokenUseCase:
    def __init__(self, repo: FcmTokenRepository):
        self.repo = repo

    async def execute(self, user_id: str, fcm_token: str):
        try:
            return await self.repo.save_fcm_token(user_id, fcm_token)
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
