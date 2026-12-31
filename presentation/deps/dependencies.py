from fastapi import Depends

from data.helpers.db import getdb
from data.impls.auth.AuthRepositoryImpl import AuthRepositoryImpl
from data.impls.auth.EmailRepositoryImpl import EmailRepositoryImpl
from data.impls.auth.VerificationTokenRepositoryImpl import VerificationTokenRepositoryImpl
from data.impls.auth.FcmTokenRepositoryImpl import FcmTokenRepositoryImpl
from data.impls.auth.TokenRepositoryImpl import TokenRepositoryImpl
from data.impls.ImageRepositoryImpl import ImageRepositoryImpl
from data.impls.tasks.ConnectionRepoImpl import ConnectionRepoImpl, connection_repo_impl
from data.impls.tasks.TaskCompletionForRoomRepoImpl import TaskCompletionForRoomRepoImpl
from data.impls.tasks.TaskCompletionRepoImpl import TaskCompletionRepoImpl
from data.impls.tasks.TaskForRoomDiscussionMessageRepoImpl import (
    TaskForRoomDiscussionMessageRepoImpl,
)
from data.impls.tasks.TaskForRoomRepoImpl import TaskForRoomRepoImpl
from data.impls.tasks.TaskRepositoryImpl import TaskRepositoryImpl
from data.impls.tasks.TaskRoomRepoImpl import TaskRoomRepoImpl
from services.email_verification_service import EmailVerificationService
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)
from domain.usecases.auth.DeleteFcmTokenUseCase import DeleteFcmTokenUseCase
from domain.usecases.auth.LogUserInUseCase import LogUserInUseCase
from domain.usecases.auth.RegisterUserUseCase import RegisterUserUseCase
from domain.usecases.auth.ResetPasswordUseCase import ResetPasswordUseCase
from domain.usecases.auth.SaveFcmTokenUseCase import SaveFcmTokenUseCase
from domain.usecases.auth.ChangeProfileUseCase import ChangeProfileUseCase
from domain.usecases.tasks.AddTaskUseCase import AddTaskUseCase
from domain.usecases.tasks.DeleteTaskUseCase import DeleteTaskUseCase
from domain.usecases.tasks.GetTasksUseCase import GetTasksUseCase
from domain.usecases.tasks.SyncDataUseCase import SyncDataUseCase
from domain.usecases.tasks.UpdateTaskUseCase import UpdateTaskUseCase
from domain.usecases.tasks.task_completion_for_room.AddTaskCompletionForRoomUseCase import AddTaskCompletionForRoomUseCase
from domain.usecases.tasks.task_completion_for_room.DeleteTaskCompletionForRoomUseCase import DeleteTaskCompletionForRoomUseCase
from domain.usecases.tasks.task_completion_for_room.LoadTaskCompletionsForRoomUseCase import LoadTaskCompletionsForRoomUseCase
from domain.usecases.tasks.task_completions.AddTaskCompletionUseCase import AddTaskCompletionUseCase
from domain.usecases.tasks.task_completions.DeleteTaskCompletionUseCase import DeleteTaskCompletionUseCase
from domain.usecases.tasks.task_completions.LoadTaskCompletionsUseCase import LoadTaskCompletions
from domain.usecases.tasks.task_for_room.AddTaskForRoomUseCase import AddTaskForRoomUseCase
from domain.usecases.tasks.task_for_room.DeleteTaskForRoomUseCase import DeleteTaskForRoomUseCase
from domain.usecases.tasks.task_for_room.GetTasksForRoomUseCase import GetTasksForRoomUseCase
from domain.usecases.tasks.task_for_room.LoadTasksForRoomByDateUseCase import LoadTasksForRoomByDateUseCase
from domain.usecases.tasks.task_for_room.UpdateTaskForRoomUseCase import UpdateTaskForRoomUseCase
from domain.usecases.tasks.task_for_room_discussion_messages.AddTaskForRoomDiscussionMessageUseCase import (
    AddTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_for_room_discussion_messages.DeleteTaskForRoomDiscussionMessageUseCase import (
    DeleteTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_for_room_discussion_messages.UpdateTaskForRoomDiscussionMessageUseCase import (
    UpdateTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_room.AddTaskRoomUseCase import AddTaskRoomUseCase
from domain.usecases.tasks.task_room.AssignUserToTaskUseCase import AssignUserToTaskUseCase
from domain.usecases.tasks.task_room.ChangeRoomPasswordUseCase import ChangeRoomPasswordUseCase
from domain.usecases.tasks.task_room.CreateGroupAdminUseCase import CreateGroupAdminUseCase
from domain.usecases.tasks.task_room.DeleteGroupUseCase import DeleteGroupUseCase
from domain.usecases.tasks.task_room.JoinTaskRoomUseCase import JoinTaskRoomUseCase
from domain.usecases.tasks.task_room.LeaveGroupUseCase import LeaveGroupUseCase
from domain.usecases.tasks.task_room.RemoveAsAdminUseCase import RemoveAsAdminUseCase
from domain.usecases.tasks.task_room.RemoveMemberFromRoomUseCase import RemoveMemberFromRoomUseCase
from domain.usecases.tasks.task_room.RemoveTaskAssignmentUseCase import RemoveTaskAssignmentUseCase
from domain.usecases.tasks.task_room.RemoveTaskRoomUseCase import RemoveTaskRoomUseCase
from domain.usecases.tasks.task_room.SaveRoomSettingsUseCase import SaveRoomSettingsUseCase
from domain.usecases.tasks.task_room.UpdateTaskRoomUseCase import UpdateTaskRoomUseCase
from domain.usecases.tasks.task_room.ValidateRoomAdminAndGetMembersUseCase import ValidateRoomAdminAndGetMembersUseCase
from domain.usecases.tasks.task_room.VerifyAndResetRoomPasswordUseCase import VerifyAndResetRoomPasswordUseCase
from domain.usecases.tasks.task_room_members.AddTaskRoomMemberUseCase import AddTaskRoomMemberUseCase
from domain.usecases.tasks.task_room_members.RemoveTaskRoomMemberUseCase import RemoveTaskRoomMemberUseCase


def get_user_repo():
    return AuthRepositoryImpl()


def get_email_repo():
    return EmailRepositoryImpl()


def get_verification_token_repo():
    return VerificationTokenRepositoryImpl()


def get_email_verification_service(
    email_repo=Depends(get_email_repo),
    verification_token_repo=Depends(get_verification_token_repo),
):
    return EmailVerificationService(email_repo, verification_token_repo)


def get_stale_updation_prevention_service():
    return StaleUpdationPreventionService()


def reset_password_use_case(
    repo=Depends(get_user_repo),
    email_verification_service=Depends(get_email_verification_service),
):
    return ResetPasswordUseCase(repo, email_verification_service)


def get_token_repo():
    return TokenRepositoryImpl()


def get_task_repo():
    return TaskRepositoryImpl()


def get_task_room_repo():
    return TaskRoomRepoImpl()


def get_task_connection_repo():
    return connection_repo_impl


def get_task_for_room_repo():
    return TaskForRoomRepoImpl()


def get_task_completion_repo():
    return TaskCompletionRepoImpl()


def get_fcm_token_repo():
    return FcmTokenRepositoryImpl()


def get_image_repo():
    return ImageRepositoryImpl()


def change_profile_use_case(
    image_repo=Depends(get_image_repo),
    user_repo=Depends(get_user_repo),
):
    return ChangeProfileUseCase(image_repo, user_repo)


def save_fcm_token_use_case(repo=Depends(get_fcm_token_repo)):
    return SaveFcmTokenUseCase(repo)


def delete_fcm_token_use_case(repo=Depends(get_fcm_token_repo)):
    return DeleteFcmTokenUseCase(repo)


def get_task_completion_for_room_repo():
    return TaskCompletionForRoomRepoImpl()


def get_auth_use_case(
    repo=Depends(get_user_repo),
    token_repo=Depends(get_token_repo),
    fcm_repo=Depends(get_fcm_token_repo),
):
    return RegisterUserUseCase(repo, token_repo, fcm_repo)


def log_in_use_case(
    repo=Depends(get_user_repo),
    token_repo=Depends(get_token_repo),
    fcm_repo=Depends(get_fcm_token_repo),
):
    return LogUserInUseCase(repo, token_repo, fcm_repo)


def add_task_use_case(
    repo=Depends(get_task_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return AddTaskUseCase(repo, conn_repo)


def get_tasks_use_case(repo=Depends(get_task_repo)):
    return GetTasksUseCase(repo)


def update_task_use_case(
    repo=Depends(get_task_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return UpdateTaskUseCase(repo, conn_repo)


def delete_task_use_case(
    repo=Depends(get_task_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return DeleteTaskUseCase(repo, conn_repo)


def remove_task_room_use_case(
    repo=Depends(get_task_room_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return RemoveTaskRoomUseCase(repo, conn_repo)


def add_task_room_use_case(
    repo=Depends(get_task_room_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return AddTaskRoomUseCase(repo, conn_repo)


def update_task_room_use_case(
    repo=Depends(get_task_room_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return UpdateTaskRoomUseCase(repo, conn_repo)


def change_room_password_use_case(
    repo=Depends(get_task_room_repo),
):
    return ChangeRoomPasswordUseCase(repo)


def verify_and_reset_room_password_use_case(
    repo=Depends(get_task_room_repo),
    auth_repo=Depends(get_user_repo),
    email_verification_service=Depends(get_email_verification_service),
):
    return VerifyAndResetRoomPasswordUseCase(
        repo, auth_repo, email_verification_service
    )


def save_room_settings_use_case(
    repo=Depends(get_task_room_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return SaveRoomSettingsUseCase(repo, conn_repo)


def create_group_admin_use_case(
    repo=Depends(get_task_room_repo),
):
    return CreateGroupAdminUseCase(repo)


def leave_group_use_case(
    repo=Depends(get_task_room_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return LeaveGroupUseCase(repo, conn_repo)


def delete_group_use_case(
    repo=Depends(get_task_room_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return DeleteGroupUseCase(repo, conn_repo)


def remove_member_from_room_use_case(
    repo=Depends(get_task_room_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return RemoveMemberFromRoomUseCase(repo, conn_repo)


def remove_as_admin_use_case(
    repo=Depends(get_task_room_repo),
):
    return RemoveAsAdminUseCase(repo)


def assign_user_to_task_use_case(
    repo=Depends(get_task_room_repo),
    auth_repo=Depends(get_user_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return AssignUserToTaskUseCase(
        repo, auth_repo, conn_repo, stale_prevention_service
    )


def remove_task_assignment_use_case(
    repo=Depends(get_task_room_repo),
    auth_repo=Depends(get_user_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return RemoveTaskAssignmentUseCase(
        repo, auth_repo, conn_repo, stale_prevention_service
    )


def add_task_room_member_use_case(
    repo=Depends(get_task_room_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return AddTaskRoomMemberUseCase(repo, conn_repo)


def remove_task_room_member_use_case(
    repo=Depends(get_task_room_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return RemoveTaskRoomMemberUseCase(repo, conn_repo)


def add_task_completion_use_case(
    repo=Depends(get_task_completion_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return AddTaskCompletionUseCase(repo, conn_repo)


def delete_task_completion_use_case(
    repo=Depends(get_task_completion_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return DeleteTaskCompletionUseCase(repo, conn_repo)


def get_task_completions_use_case(repo=Depends(get_task_completion_repo)):
    return LoadTaskCompletions(repo)


def add_task_completion_for_room_use_case(
    repo=Depends(get_task_completion_for_room_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return AddTaskCompletionForRoomUseCase(
        repo, conn_repo, stale_prevention_service
    )


def delete_task_completion_for_room_use_case(
    repo=Depends(get_task_completion_for_room_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return DeleteTaskCompletionForRoomUseCase(
        repo, conn_repo, stale_prevention_service
    )


def get_task_completions_for_room_use_case(
    repo=Depends(get_task_completion_for_room_repo),
    room_repo=Depends(get_task_room_repo),
):
    return LoadTaskCompletionsForRoomUseCase(repo, room_repo)


def validate_room_admin_and_get_members_use_case(repo=Depends(get_task_room_repo)):
    return ValidateRoomAdminAndGetMembersUseCase(repo)


def join_task_room_use_case(
    room_repo=Depends(get_task_room_repo),
    task_for_room_repo=Depends(get_task_for_room_repo),
    completion_for_room_repo=Depends(get_task_completion_for_room_repo),
    auth_repo=Depends(get_user_repo),
    conn_repo=Depends(get_task_connection_repo),
):
    return JoinTaskRoomUseCase(
        room_repo, task_for_room_repo, completion_for_room_repo, auth_repo, conn_repo
    )


def add_task_for_room_use_case(
    repo=Depends(get_task_for_room_repo),
    auth_repo=Depends(get_user_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return AddTaskForRoomUseCase(
        repo, auth_repo, conn_repo, stale_prevention_service
    )


def update_task_for_room_use_case(
    repo=Depends(get_task_for_room_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return UpdateTaskForRoomUseCase(repo, conn_repo, stale_prevention_service)


def delete_task_for_room_use_case(
    repo=Depends(get_task_for_room_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return DeleteTaskForRoomUseCase(repo, conn_repo, stale_prevention_service)


def get_tasks_for_room_use_case(
    repo=Depends(get_task_for_room_repo),
    room_repo=Depends(get_task_room_repo),
):
    return GetTasksForRoomUseCase(repo, room_repo)


def load_tasks_for_room_by_date_use_case(
    repo=Depends(get_task_for_room_repo),
    room_repo=Depends(get_task_room_repo),
):
    return LoadTasksForRoomByDateUseCase(repo, room_repo)


def get_task_for_room_discussion_message_repo():
    return TaskForRoomDiscussionMessageRepoImpl()


def add_task_for_room_discussion_message_use_case(
    repo=Depends(get_task_for_room_discussion_message_repo),
    room_repo=Depends(get_task_room_repo),
    auth_repo=Depends(get_user_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return AddTaskForRoomDiscussionMessageUseCase(
        repo, room_repo, auth_repo, conn_repo, stale_prevention_service
    )


def update_task_for_room_discussion_message_use_case(
    repo=Depends(get_task_for_room_discussion_message_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return UpdateTaskForRoomDiscussionMessageUseCase(
        repo, conn_repo, stale_prevention_service
    )


def delete_task_for_room_discussion_message_use_case(
    repo=Depends(get_task_for_room_discussion_message_repo),
    conn_repo=Depends(get_task_connection_repo),
    stale_prevention_service=Depends(get_stale_updation_prevention_service),
):
    return DeleteTaskForRoomDiscussionMessageUseCase(
        repo, conn_repo, stale_prevention_service
    )


def sync_data_use_case(
    task_repo=Depends(get_task_repo),
    completion_repo=Depends(get_task_completion_repo),
    room_repo=Depends(get_task_room_repo),
    task_for_room_repo=Depends(get_task_for_room_repo),
    completion_for_room_repo=Depends(get_task_completion_for_room_repo),
    auth_repo=Depends(get_user_repo),
    discussion_message_repo=Depends(get_task_for_room_discussion_message_repo),
):
    return SyncDataUseCase(
        task_repo,
        completion_repo,
        room_repo,
        task_for_room_repo,
        completion_for_room_repo,
        auth_repo,
        discussion_message_repo,
    )
