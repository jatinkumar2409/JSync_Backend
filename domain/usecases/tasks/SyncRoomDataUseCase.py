from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.sync_schema import RoomSyncDataDto
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.task_room_schema import RoomMemberWithUserInfo, TaskRoomDto
from data.schemas.user_schema import User_Schema
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class SyncRoomDataUseCase:
    def __init__(
        self,
        room_repo: TaskRoomRepo,
        task_for_room_repo: TaskForRoomRepo,
        completion_for_room_repo: TaskCompletionForRoomRepo,
        auth_repo: AuthRepository,
    ):
        self.room_repo = room_repo
        self.task_for_room_repo = task_for_room_repo
        self.completion_for_room_repo = completion_for_room_repo
        self.auth_repo = auth_repo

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

            settings_map = await self.room_repo.get_room_settings_map(room_ids)
            rooms_dto = [
                TaskRoomDto.from_model(r, settings=settings_map.get(r.id))
                for r in rooms
            ]
            tasks_dto = [TaskForRoomDto.from_model(t) for t in tasks_for_room]
            completions_dto = [
                TaskCompletionForRoomDto.from_model(tc)
                for tc in completions_for_room
            ]

            member_user_ids = list({m.member_id for m in room_members})
            users = await self.auth_repo.get_users_by_ids(member_user_ids)
            users_by_id = {u.id: u for u in users}

            members_dto: list[RoomMemberWithUserInfo] = []
            for m in room_members:
                user_obj = users_by_id.get(m.member_id)
                member_dto = TaskRoomMemberDto(
                    memberId=m.member_id,
                    taskRoomId=m.task_room_id,
                    isAdmin=m.isAdmin,
                    version=m.version,
                    removedOn=int(m.removedOn.timestamp() * 1000)
                    if m.removedOn
                    else None,
                )
                user_dto = User_Schema(
                    id=user_obj.id if user_obj else m.member_id,
                    name=user_obj.name if user_obj else "",
                    email=user_obj.email if user_obj else "",
                    profile=user_obj.profile if user_obj else None,
                )
                members_dto.append(
                    RoomMemberWithUserInfo(
                        room_member_info=member_dto,
                        user_info=user_dto,
                    )
                )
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
