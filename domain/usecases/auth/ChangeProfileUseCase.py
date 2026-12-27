from data.helpers.exceptions import RepoException, UseCaseException
from domain.repos.ImageRepository import ImageRepository
from domain.repos.auth.AuthRepository import AuthRepository


class ChangeProfileUseCase:
    def __init__(self, image_repo: ImageRepository, user_repo: AuthRepository):
        self.image_repo = image_repo
        self.user_repo = user_repo

    async def execute(self, user_id: str, image: bytearray) -> str:
        try:
            profile_url = await self.image_repo.upload_image(
                image, public_id=f"user_profiles/{user_id}"
            )
            await self.user_repo.update_profile(user_id, profile_url)
            return profile_url
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
