from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

from data.helpers.exceptions import (
    StaleTaskForRoom,
    StaleTaskRoom,
    StaleTaskRoomMember,
    TokenExpiredException,
    TokenValidationException,
    UseCaseException,
)
from data.helpers.jwt_auth import verify_token
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_schema import CreateTaskForRoomDTO, TaskForRoomDto
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.task_room_schema import (
    AddTaskRoomDto,
    ChangeRoomPasswordRequest,
    CreateGroupAdminRequest,
    JoinRoomResponseDto,
    RemoveAsAdminRequest,
    RemoveMemberFromRoomRequest,
    SaveRoomSettingsRequest,
    TaskRoomDto,
    VerifyAndResetRoomPasswordRequest,
)
from data.schemas.websocket_message import (
    AddMemberToRoomMessage,
    AddTaskForRoomMessage,
    AssignTaskMessage,
    DeleteTaskForRoomMessage,
    JoinMemberMessage,
    RemoveMemberMessage,
    UnassignTaskMessage,
    UpdateRoomMessage,
    UpdateTaskForRoomMessage,
)
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.usecases.tasks.task_for_room.AddTaskForRoomUseCase import AddTaskForRoomUseCase
from domain.usecases.tasks.task_for_room.DeleteTaskForRoomUseCase import DeleteTaskForRoomUseCase
from domain.usecases.tasks.task_for_room.GetTasksForRoomUseCase import GetTasksForRoomUseCase
from domain.usecases.tasks.task_for_room.LoadTasksForRoomByDateUseCase import LoadTasksForRoomByDateUseCase
from domain.usecases.tasks.task_for_room.UpdateTaskForRoomUseCase import UpdateTaskForRoomUseCase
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
from domain.usecases.tasks.task_room.VerifyAndResetRoomPasswordUseCase import (
    VerifyAndResetRoomPasswordUseCase,
)
from domain.usecases.tasks.task_room_members.AddTaskRoomMemberUseCase import AddTaskRoomMemberUseCase
from domain.usecases.tasks.task_room_members.RemoveTaskRoomMemberUseCase import RemoveTaskRoomMemberUseCase
from presentation.deps.dependencies import (
    add_task_for_room_use_case,
    add_task_room_member_use_case,
    add_task_room_use_case,
    assign_user_to_task_use_case,
    change_room_password_use_case,
    create_group_admin_use_case,
    delete_group_use_case,
    delete_task_for_room_use_case,
    get_task_connection_repo,
    get_task_room_repo,
    get_tasks_for_room_use_case,
    join_task_room_use_case,
    leave_group_use_case,
    load_tasks_for_room_by_date_use_case,
    remove_as_admin_use_case,
    remove_member_from_room_use_case,
    remove_task_assignment_use_case,
    remove_task_room_member_use_case,
    remove_task_room_use_case,
    save_room_settings_use_case,
    update_task_for_room_use_case,
    update_task_room_use_case,
    verify_and_reset_room_password_use_case,
)

task_for_room_router = APIRouter()


class JoinTaskRoomDto(BaseModel):
    roomId: str
    password: str


@task_for_room_router.post("/add_task_room")
async def add_task_room(
    request: Request,
    add_task_room_dto: AddTaskRoomDto,
    usecase: AddTaskRoomUseCase = Depends(add_task_room_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(add_task_room_dto)
        return {"success": True}
    except StaleTaskRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/join_task_room", response_model=JoinRoomResponseDto)
@task_for_room_router.post("/join_room", response_model=JoinRoomResponseDto)
async def join_task_room(
    request: Request,
    join_dto: JoinTaskRoomDto,
    usecase: JoinTaskRoomUseCase = Depends(join_task_room_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        response_dto = await usecase.execute(
            room_id=join_dto.roomId, password=join_dto.password, user_id=user_id
        )
        return response_dto
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.put("/update_task_room")
async def update_task_room(
    request: Request,
    task_room_dto: TaskRoomDto,
    usecase: UpdateTaskRoomUseCase = Depends(update_task_room_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_room_dto)
        return {"success": True}
    except StaleTaskRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/change_room_password")
async def change_room_password(
    request: Request,
    req: ChangeRoomPasswordRequest,
    usecase: ChangeRoomPasswordUseCase = Depends(change_room_password_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        await usecase.execute(
            room_id=req.roomId,
            user_id=user_id,
            old_password=req.oldPassword,
            new_password=req.newPassword,
        )
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/verify_and_reset_room_password")
async def verify_and_reset_room_password(
    request: Request,
    req: VerifyAndResetRoomPasswordRequest,
    usecase: VerifyAndResetRoomPasswordUseCase = Depends(
        verify_and_reset_room_password_use_case
    ),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        await usecase.execute(
            room_id=req.roomId,
            user_id=user_id,
            token=req.token,
            password=req.password,
        )
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/save_room_settings")
async def save_room_settings(
    request: Request,
    req: SaveRoomSettingsRequest,
    usecase: SaveRoomSettingsUseCase = Depends(save_room_settings_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        await usecase.execute(
            room_id=req.roomId,
            user_id=user_id,
            allow_members_to_create_tasks=req.allow_members_to_create_tasks,
            allow_members_to_assign_tasks=req.allow_members_to_assign_tasks,
        )
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/create_group_admin")
async def create_group_admin(
    request: Request,
    req: CreateGroupAdminRequest,
    usecase: CreateGroupAdminUseCase = Depends(create_group_admin_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        await usecase.execute(
            room_id=req.roomId,
            user_id=user_id,
            member_id=req.memberId,
        )
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/leave_group")
async def leave_group(
    request: Request,
    room_id: str,
    usecase: LeaveGroupUseCase = Depends(leave_group_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        await usecase.execute(room_id=room_id, user_id=user_id)
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.delete("/delete_group")
async def delete_group(
    request: Request,
    room_id: str,
    usecase: DeleteGroupUseCase = Depends(delete_group_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        await usecase.execute(room_id=room_id, user_id=user_id)
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/remove_member_from_room")
async def remove_member_from_room(
    request: Request,
    req: RemoveMemberFromRoomRequest,
    usecase: RemoveMemberFromRoomUseCase = Depends(
        remove_member_from_room_use_case
    ),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        caller_id = payload["id"]
        await usecase.execute(
            room_id=req.roomId,
            caller_id=caller_id,
            member_id=req.memberId,
        )
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/remove_as_admin")
async def remove_as_admin(
    request: Request,
    req: RemoveAsAdminRequest,
    usecase: RemoveAsAdminUseCase = Depends(remove_as_admin_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        caller_id = payload["id"]
        await usecase.execute(
            room_id=req.roomId,
            caller_id=caller_id,
            member_id=req.memberId,
        )
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.delete("/remove_task_room")
async def remove_task_room(
    request: Request,
    task_room_id: str,
    version: int,
    usecase: RemoveTaskRoomUseCase = Depends(remove_task_room_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_room_id, version)
        return {"success": True}
    except StaleTaskRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/add_task_for_room")
async def add_task_for_room(
    request: Request,
    task_dto: CreateTaskForRoomDTO,
    usecase: AddTaskForRoomUseCase = Depends(add_task_for_room_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_dto, user_id=payload["id"])
        return {"success": True}
    except StaleTaskForRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.put("/update_task_for_room")
async def update_task_for_room(
    request: Request,
    task_dto: TaskForRoomDto,
    usecase: UpdateTaskForRoomUseCase = Depends(update_task_for_room_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_dto, user_id=payload["id"])
        return {"success": True}
    except StaleTaskForRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.delete("/delete_task_for_room")
async def delete_task_for_room(
    request: Request,
    task_for_room_id: str,
    room_id: str,
    version: int,
    usecase: DeleteTaskForRoomUseCase = Depends(delete_task_for_room_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(
            room_id, task_for_room_id, version, user_id=payload["id"]
        )
        return {"success": True}
    except StaleTaskForRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.get("/get_tasks_for_room", response_model=list[TaskForRoomDto])
async def get_tasks_for_room(
    request: Request,
    room_id: str,
    usecase: GetTasksForRoomUseCase = Depends(get_tasks_for_room_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        return await usecase.execute(room_id=room_id, user_id=user_id)
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.get("/load_tasks_for_room", response_model=list[TaskForRoomDto])
async def load_tasks_for_room(
    request: Request,
    room_id: str,
    start: int,
    end: int,
    usecase: LoadTasksForRoomByDateUseCase = Depends(
        load_tasks_for_room_by_date_use_case
    ),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        return await usecase.execute(
            start_of_day=start,
            end_of_day=end,
            room_id=room_id,
            user_id=user_id,
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/assign_user_to_task")
async def assign_user_to_task(
    request: Request,
    assignment_dto: TaskForRoomAssigneeDto,
    usecase: AssignUserToTaskUseCase = Depends(assign_user_to_task_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(assignment_dto, user_id=payload["id"])
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.delete("/remove_task_assignment")
async def remove_task_assignment(
    request: Request,
    room_id: str,
    task_for_room_id: str,
    assignee_id: str,
    usecase: RemoveTaskAssignmentUseCase = Depends(remove_task_assignment_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(
            room_id,
            task_for_room_id,
            assignee_id,
            removed_by=payload["id"],
        )
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/add_task_room_member")
async def add_task_room_member(
    request: Request,
    member_dto: TaskRoomMemberDto,
    usecase: AddTaskRoomMemberUseCase = Depends(add_task_room_member_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(member_dto)
        return {"success": True}
    except StaleTaskRoomMember as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.delete("/remove_task_room_member")
async def remove_task_room_member(
    request: Request,
    member_id: str,
    task_room_id: str,
    version: int,
    usecase: RemoveTaskRoomMemberUseCase = Depends(remove_task_room_member_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(member_id, task_room_id, version)
        return {"success": True}
    except StaleTaskRoomMember as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    except StaleTaskRoomMember as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
