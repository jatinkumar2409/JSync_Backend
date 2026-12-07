from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.sync_schema import RoomSyncDataDto
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.task_room_schema import TaskRoomDto
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class SyncRoomDataUseCase:
    def __init__(
        self,
        room_repo: TaskRoomRepo,
        task_for_room_repo: TaskForRoomRepo,
        completion_for_room_repo: TaskCompletionForRoomRepo,
    ):
        self.room_repo = room_repo
        self.task_for_room_repo = task_for_room_repo
        self.completion_for_room_repo = completion_for_room_repo

    async def execute(self, user_id: str, after_seq: int) -> RoomSyncDataDto:
        try:
            room_ids = await self.room_repo.get_user_active_room_ids(user_id)
            if not room_ids:
                return RoomSyncDataDto(
                    rooms=[],
                    tasksForRoom=[],
                    taskCompletionsForRoom=[],
                    roomMembers=[],
                    taskAssignments=[],
                    maxSeq=after_seq,
                )

            rooms = await self.room_repo.load_rooms_after_seq(room_ids, after_seq)
            tasks_for_room = (
                await self.task_for_room_repo.load_tasks_for_rooms_after_seq(
                    room_ids, after_seq
                )
            )
            completions_for_room = (
                await self.completion_for_room_repo.load_task_completions_for_rooms_after_seq(
                    room_ids, after_seq
                )
            )
            room_members = await self.room_repo.load_room_members_after_seq(
                room_ids, after_seq
            )
            assignments = await self.room_repo.load_task_assignments_after_seq(
                room_ids, after_seq
            )

            rooms_dto = [
                TaskRoomDto(
                    id=r.id,
                    creatorId=r.creator_id,
                    title=r.title,
                    password=r.password,
                    updatedAt=int(r.updated_at.timestamp() * 1000)
                    if r.updated_at
                    else 0,
                    createdAt=int(r.createdAt.timestamp() * 1000) if r.createdAt else 0,
                    version=r.version,
                    isDeleted=r.is_deleted,
                    seq=r.seq or 0,
                )
                for r in rooms
            ]
            tasks_dto = [TaskForRoomDto.from_model(t) for t in tasks_for_room]
            completions_dto = [
                TaskCompletionForRoomDto.from_model(tc)
                for tc in completions_for_room
            ]
            members_dto = [
                TaskRoomMemberDto(
                    memberId=m.member_id,
                    taskRoomId=m.task_room_id,
                    isAdmin=m.isAdmin,
                    version=m.version,
                    removedOn=int(m.removedOn.timestamp() * 1000)
                    if m.removedOn
                    else None,
                    seq=m.seq or 0,
                )
                for m in room_members
            ]
            assignments_dto = [
                TaskForRoomAssigneeDto(
                    roomId=a.room_id,
                    taskForRoomId=a.task_for_room_id,
                    assigneeId=a.assignee_id,
                    assignerId=a.assigner_id,
                    assignedAt=int(a.assigned_at.timestamp() * 1000)
                    if a.assigned_at
                    else 0,
                    version=a.version,
                    seq=a.seq or 0,
                )
                for a in assignments
            ]

            all_seqs = (
                [r.seq for r in rooms]
                + [t.seq for t in tasks_for_room]
                + [tc.seq for tc in completions_for_room]
                + [m.seq for m in room_members]
                + [a.seq for a in assignments]
            )
            max_seq = max(all_seqs) if all_seqs else after_seq

            return RoomSyncDataDto(
                rooms=rooms_dto,
                tasksForRoom=tasks_dto,
                taskCompletionsForRoom=completions_dto,
                roomMembers=members_dto,
                taskAssignments=assignments_dto,
                maxSeq=max_seq,
            )
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
