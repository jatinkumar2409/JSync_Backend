from data.helpers.exceptions import (
    RepoException,
    StaleVersionException,
    UseCaseException,
)
from data.helpers.password_hashing import verify_password
from data.models.task_room_member_model import TaskRoomMember
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.task_room_schema import (
    JoinRoomResponseDto,
    RoomMemberWithUserInfo,
    TaskRoomDto,
)
from data.schemas.user_schema import User_Schema
from data.schemas.websocket_message import JoinMemberMessage
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class JoinTaskRoomUseCase:
    def __init__(
        self,
        room_repo: TaskRoomRepo,
        task_for_room_repo: TaskForRoomRepo,
        completion_for_room_repo: TaskCompletionForRoomRepo,
        auth_repo: AuthRepository,
        conn_repo: ConnectionRepository = None,
    ):
        self.room_repo = room_repo
        self.task_for_room_repo = task_for_room_repo
        self.completion_for_room_repo = completion_for_room_repo
        self.auth_repo = auth_repo
        self.conn_repo = conn_repo

    async def execute(
        self, room_id: str, password: str, user_id: str
    ) -> JoinRoomResponseDto:
        try:
            # 1. Fetch task room
            room = await self.room_repo.get_task_room(room_id)
            if room is None:
                raise UseCaseException("Task room does not exist")

            # 2. Verify password
            if not verify_password(password, room.password) and room.password != password:
                raise UseCaseException("Invalid password")

            # 3. Add joining member to room
            existing_member = await self.room_repo.get_task_room_member(
                room_id=room_id, member_id=user_id
            )
            member = TaskRoomMember(
                member_id=user_id,
                task_room_id=room_id,
                isAdmin=False,
                version=existing_member.version + 1
                if existing_member is not None and existing_member.removedOn is not None
                else 1,
                removedOn=None,
            )
            await self.room_repo.save_task_room_member(member)

            # Broadcast join event to other room members
            if self.conn_repo is not None:
                member_dto = TaskRoomMemberDto(
                    memberId=user_id,
                    taskRoomId=room_id,
                    isAdmin=False,
                    version=member.version,
                    joinedAt=int(member.joinedAt.timestamp() * 1000)
                    if member.joinedAt
                    else None,
                )
                await self.conn_repo.broadcast_to_room(
                    room_id,
                    JoinMemberMessage(taskRoomId=room_id, member=member_dto),
                    exclude_ids=[user_id],
                )

            # 4. Construct room_info DTO
            room_settings = await self.room_repo.get_room_settings(room_id)
            room_dto = TaskRoomDto.from_model(room, settings=room_settings)

            # 5. Load room members & users
            room_members = await self.room_repo.get_room_members(room_id)
            member_user_ids = [m.member_id for m in room_members]
            if room.creator_id not in member_user_ids:
                member_user_ids.append(room.creator_id)

            users = await self.auth_repo.get_users_by_ids(member_user_ids)
            users_by_id = {u.id: u for u in users}

            members_list: list[RoomMemberWithUserInfo] = []
            seen_user_ids = set()

            for m in room_members:
                seen_user_ids.add(m.member_id)
                user_obj = users_by_id.get(m.member_id)
                if user_obj:
                    member_dto = TaskRoomMemberDto(
                        memberId=m.member_id,
                        taskRoomId=m.task_room_id,
                        isAdmin=m.isAdmin,
                        version=m.version,
                        joinedAt=int(m.joinedAt.timestamp() * 1000)
                        if m.joinedAt
                        else None,
                        removedOn=int(m.removedOn.timestamp() * 1000)
                        if m.removedOn
                        else None,
                    )
                    user_dto = User_Schema(
                        id=user_obj.id,
                        name=user_obj.name,
                        email=user_obj.email,
                        profile=user_obj.profile,
                    )
                    members_list.append(
                        RoomMemberWithUserInfo(
                            room_member_info=member_dto,
                            user_info=user_dto,
                        )
                    )

            if room.creator_id not in seen_user_ids:
                creator_user = users_by_id.get(room.creator_id)
                if creator_user:
                    creator_member_dto = TaskRoomMemberDto(
                        memberId=creator_user.id,
                        taskRoomId=room_id,
                        isAdmin=True,
                        version=1,
                        joinedAt=None,
                        removedOn=None,
                    )
                    creator_user_dto = User_Schema(
                        id=creator_user.id,
                        name=creator_user.name,
                        email=creator_user.email,
                        profile=creator_user.profile,
                    )
                    members_list.append(
                        RoomMemberWithUserInfo(
                            room_member_info=creator_member_dto,
                            user_info=creator_user_dto,
                        )
                    )

            # 6. Load room tasks (non-deleted)
            tasks = await self.task_for_room_repo.get_tasks_for_room(room_id)
            tasks_dto = [TaskForRoomDto.from_model(t) for t in tasks]

            # 7. Load task completions (non-deleted)
            completions = (
                await self.completion_for_room_repo.get_task_completions_for_room(
                    room_id
                )
            )
            completions_dto = [
                TaskCompletionForRoomDto.from_model(tc) for tc in completions
            ]

            # 8. Load task assignees
            assignees = await self.room_repo.get_task_assignments(room_id)
            assignees_dto = [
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
                for a in assignees
            ]

            return JoinRoomResponseDto(
                room_info=room_dto,
                members=members_list,
                tasks=tasks_dto,
                taskCompletions=completions_dto,
                taskAssignees=assignees_dto,
            )
        except StaleVersionException:
            raise
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
