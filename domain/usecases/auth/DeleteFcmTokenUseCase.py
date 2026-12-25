from data.helpers.exceptions import RepoException, UseCaseException
from domain.repos.auth.FcmTokenRepository import FcmTokenRepository


class DeleteFcmTokenUseCase:
    def __init__(self, repo: FcmTokenRepository):
        self.repo = repo

    async def execute(self, fcm_token: str):
        try:
            await self.repo.delete_fcm_token(fcm_token)
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
