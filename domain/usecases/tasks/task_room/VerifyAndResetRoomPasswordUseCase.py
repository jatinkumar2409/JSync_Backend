from data.helpers.exceptions import RepoException, UseCaseException
from data.helpers.password_hashing import hash_password
from data.models.verification_token_model import VerificationTokenIntent
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo
from services.email_verification_service import EmailVerificationService


class VerifyAndResetRoomPasswordUseCase:
    def __init__(
        self,
        room_repo: TaskRoomRepo,
        auth_repo: AuthRepository,
        email_verification_service: EmailVerificationService,
    ):
        self.room_repo = room_repo
        self.auth_repo = auth_repo
        self.email_verification_service = email_verification_service

    async def execute(
        self,
        room_id: str,
        user_id: str,
        token: str,
        password: str,
    ) -> bool:
        try:
            if not password:
                raise UseCaseException("Password cannot be empty")
            new_password_hash = hash_password(password)

            room = await self.room_repo.get_task_room(room_id)
            if room is None:
                raise UseCaseException("Task room does not exist")

            is_admin = await self.room_repo.is_user_admin(room_id, user_id)
            if not is_admin:
                raise UseCaseException(
                    "Only room admins can reset the room password"
                )

            email = await self.email_verification_service.verify_token(
                token,
                VerificationTokenIntent.ROOM_PASSWORD_RESET,
            )
            if email is None:
                raise UseCaseException("Invalid or expired verification token")

            token_user = await self.auth_repo.get_user_from_email(email)
            if token_user is None:
                raise UseCaseException("User not found")

            is_token_user_admin = await self.room_repo.is_user_admin(
                room_id, token_user.id
            )
            if not is_token_user_admin:
                raise UseCaseException(
                    "Admin's email required to get the verification code"
                )

            if token_user.id != user_id:
                raise UseCaseException(
                    "Something went wrong . Please try again later"
                )

            await self.room_repo.update_room_password(
                room_id, new_password_hash
            )

            return True
        except UseCaseException:
            raise
        except ValueError as e:
            raise UseCaseException(str(e))
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
