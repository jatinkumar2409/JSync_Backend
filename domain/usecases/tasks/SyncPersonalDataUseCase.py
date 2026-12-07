from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.sync_schema import PersonalSyncDataDto
from data.schemas.task_completion_schema import TaskCompletionDto
from data.schemas.task_schema import TaskDTO
from domain.repos.tasks.TaskCompletionRepo import TaskCompletionRepo
from domain.repos.tasks.TaskRepository import TaskRepository


class SyncPersonalDataUseCase:
    def __init__(
        self, task_repo: TaskRepository, completion_repo: TaskCompletionRepo
    ):
        self.task_repo = task_repo
        self.completion_repo = completion_repo

    async def execute(self, user_id: str, after_seq: int) -> PersonalSyncDataDto:
        try:
            tasks = await self.task_repo.load_personal_tasks_after_seq(
                user_id, after_seq
            )
            completions = (
                await self.completion_repo.load_personal_task_completions_after_seq(
                    user_id, after_seq
                )
            )

            tasks_dto = [TaskDTO.from_model(t) for t in tasks]
            completions_dto = [TaskCompletionDto.from_model(tc) for tc in completions]

            all_seqs = [t.seq for t in tasks] + [tc.seq for tc in completions]
            max_seq = max(all_seqs) if all_seqs else after_seq

            return PersonalSyncDataDto(
                tasks=tasks_dto,
                taskCompletions=completions_dto,
                maxSeq=max_seq,
            )
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
