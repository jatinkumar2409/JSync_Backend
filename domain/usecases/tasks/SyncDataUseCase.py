import asyncio

from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.sync_schema import (
    PersonalSyncDataDto,
    RoomSyncDataDto,
    UnifiedSyncDataDto,
)
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.task_completion_schema import TaskCompletionDto
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_discussion_message_schema import (
    TaskForRoomDiscussionMessageDto,
)
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.task_room_schema import RoomMemberWithUserInfo, TaskRoomDto
from data.schemas.task_schema import TaskDTO
from data.schemas.user_schema import User_Schema
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo
from domain.repos.tasks.TaskCompletionRepo import TaskCompletionRepo
from domain.repos.tasks.TaskForRoomDiscussionMessageRepo import (
    TaskForRoomDiscussionMessageRepo,
)
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from domain.repos.tasks.TaskRepository import TaskRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class SyncDataUseCase:
    def __init__(
        self,
        task_repo: TaskRepository,
        completion_repo: TaskCompletionRepo,
        room_repo: TaskRoomRepo,
        task_for_room_repo: TaskForRoomRepo,
        completion_for_room_repo: TaskCompletionForRoomRepo,
        auth_repo: AuthRepository,
        discussion_message_repo: TaskForRoomDiscussionMessageRepo,
    ):
        self.task_repo = task_repo
        self.completion_repo = completion_repo
        self.room_repo = room_repo
        self.task_for_room_repo = task_for_room_repo
        self.completion_for_room_repo = completion_for_room_repo
        self.auth_repo = auth_repo
        self.discussion_message_repo = discussion_message_repo

    async def execute(self, user_id: str, after_seq: int) -> UnifiedSyncDataDto:
        try:
            tasks_task, completions_task, room_ids_task = await asyncio.gather(
                self.task_repo.load_personal_tasks_after_seq(user_id, after_seq),
                self.completion_repo.load_personal_task_completions_after_seq(
                    user_id, after_seq
                ),
                self.room_repo.get_user_active_room_ids(user_id),
            )

            tasks_dto = [TaskDTO.from_model(t) for t in tasks_task]
            completions_dto = [
                TaskCompletionDto.from_model(tc) for tc in completions_task
            ]

            all_personal_seqs = [
                t.seq for t in tasks_task if getattr(t, "seq", None) is not None
            ] + [
                tc.seq
                for tc in completions_task
                if getattr(tc, "seq", None) is not None
            ]
            personal_max_seq = (
                max(all_personal_seqs) if all_personal_seqs else after_seq
            )

            personal_sync_data = PersonalSyncDataDto(
                tasks=tasks_dto,
                taskCompletions=completions_dto,
                maxSeq=personal_max_seq,
            )

            room_ids = room_ids_task
            all_room_seqs: list[int] = []

            if not room_ids:
                room_sync_data = RoomSyncDataDto(
                    rooms=[],
                    tasksForRoom=[],
                    taskCompletionsForRoom=[],
                    roomMembers=[],
                    taskAssignments=[],
                    taskDiscussionMessages=[],
                    maxSeq=after_seq,
                )
            else:
                (
                    rooms,
                    tasks_for_room,
                    completions_for_room,
                    room_members,
                    assignments,
                    discussion_messages,
                    settings_map,
                ) = await asyncio.gather(
                    self.room_repo.load_rooms_after_seq(room_ids, after_seq),
                    self.task_for_room_repo.load_tasks_for_rooms_after_seq(
                        room_ids, after_seq
                    ),
                    self.completion_for_room_repo.load_task_completions_for_rooms_after_seq(
                        room_ids, after_seq
                    ),
                    self.room_repo.load_room_members_after_seq(room_ids, after_seq),
                    self.room_repo.load_task_assignments_after_seq(
                        room_ids, after_seq
                    ),
                    self.discussion_message_repo.load_discussion_messages_for_rooms_after_seq(
                        room_ids, after_seq
                    ),
                    self.room_repo.get_room_settings_map(room_ids),
                )

                rooms_dto = [
                    TaskRoomDto.from_model(r, settings=settings_map.get(r.id))
                    for r in rooms
                ]
                tasks_for_room_dto = [
                    TaskForRoomDto.from_model(t) for t in tasks_for_room
                ]
                completions_for_room_dto = [
                    TaskCompletionForRoomDto.from_model(tc)
                    for tc in completions_for_room
                ]
                discussion_messages_dto = [
                    TaskForRoomDiscussionMessageDto.from_model(dm)
                    for dm in discussion_messages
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
                        joinedAt=int(m.joinedAt.timestamp() * 1000)
                        if m.joinedAt
                        else None,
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

                all_room_seqs = (
                    [r.seq for r in rooms if getattr(r, "seq", None) is not None]
                    + [
                        t.seq
                        for t in tasks_for_room
                        if getattr(t, "seq", None) is not None
                    ]
                    + [
                        tc.seq
                        for tc in completions_for_room
                        if getattr(tc, "seq", None) is not None
                    ]
                    + [
                        m.seq
                        for m in room_members
                        if getattr(m, "seq", None) is not None
                    ]
                    + [
                        a.seq
                        for a in assignments
                        if getattr(a, "seq", None) is not None
                    ]
                    + [
                        dm.seq
                        for dm in discussion_messages
                        if getattr(dm, "seq", None) is not None
                    ]
                )
                room_max_seq = max(all_room_seqs) if all_room_seqs else after_seq

                room_sync_data = RoomSyncDataDto(
                    rooms=rooms_dto,
                    tasksForRoom=tasks_for_room_dto,
                    taskCompletionsForRoom=completions_for_room_dto,
                    roomMembers=members_dto,
                    taskAssignments=assignments_dto,
                    taskDiscussionMessages=discussion_messages_dto,
                    maxSeq=room_max_seq,
                )

            all_combined_seqs = all_personal_seqs + all_room_seqs
            overall_max_seq = (
                max(all_combined_seqs) if all_combined_seqs else after_seq
            )

            return UnifiedSyncDataDto(
                personalData=personal_sync_data,
                roomData=room_sync_data,
                maxSeq=overall_max_seq,
            )
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
