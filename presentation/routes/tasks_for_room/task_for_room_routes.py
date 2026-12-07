from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

from data.helpers.exceptions import (
    StaleTaskForRoom,
    StaleTaskRoom,
    StaleTaskRoomMember,
    TokenExpiredException,
    UseCaseException,
)
from data.helpers.jwt_auth import verify_token
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.task_room_schema import TaskRoomDto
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
from domain.usecases.tasks.task_room.JoinTaskRoomUseCase import JoinTaskRoomUseCase
from domain.usecases.tasks.task_room.RemoveTaskAssignmentUseCase import RemoveTaskAssignmentUseCase
from domain.usecases.tasks.task_room.RemoveTaskRoomUseCase import RemoveTaskRoomUseCase
from domain.usecases.tasks.task_room.UpdateTaskRoomUseCase import UpdateTaskRoomUseCase
from domain.usecases.tasks.task_room_members.AddTaskRoomMemberUseCase import AddTaskRoomMemberUseCase
from domain.usecases.tasks.task_room_members.RemoveTaskRoomMemberUseCase import RemoveTaskRoomMemberUseCase
from presentation.deps.dependencies import (
    add_task_for_room_use_case,
    add_task_room_member_use_case,
    add_task_room_use_case,
    assign_user_to_task_use_case,
    delete_task_for_room_use_case,
    get_task_connection_repo,
    get_tasks_for_room_use_case,
    join_task_room_use_case,
    load_tasks_for_room_by_date_use_case,
    remove_task_assignment_use_case,
    remove_task_room_member_use_case,
    remove_task_room_use_case,
    update_task_for_room_use_case,
    update_task_room_use_case,
)

task_for_room_router = APIRouter()


class JoinTaskRoomDto(BaseModel):
    roomId: str
    password: str


@task_for_room_router.post("/add_task_room")
async def add_task_room(
    request: Request,
    task_room_dto: TaskRoomDto,
    usecase: AddTaskRoomUseCase = Depends(add_task_room_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_room_dto)
        await conn_repo.broadcast_to_room(
            task_room_dto.id,
            UpdateRoomMessage(taskRoomId=task_room_dto.id, room=task_room_dto),
        )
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


@task_for_room_router.post("/join_task_room")
async def join_task_room(
    request: Request,
    join_dto: JoinTaskRoomDto,
    usecase: JoinTaskRoomUseCase = Depends(join_task_room_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        room = await usecase.execute(
            room_id=join_dto.roomId, password=join_dto.password, user_id=user_id
        )
        member_dto = TaskRoomMemberDto(
            memberId=user_id, taskRoomId=join_dto.roomId, isAdmin=False, version=1
        )
        await conn_repo.broadcast_to_room(
            join_dto.roomId,
            JoinMemberMessage(taskRoomId=join_dto.roomId, member=member_dto),
        )
        return {"success": True, "room": jsonable_encoder(room)}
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
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_room_dto)
        await conn_repo.broadcast_to_room(
            task_room_dto.id,
            UpdateRoomMessage(taskRoomId=task_room_dto.id, room=task_room_dto),
        )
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
    task_dto: TaskForRoomDto,
    usecase: AddTaskForRoomUseCase = Depends(add_task_for_room_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_dto)
        await conn_repo.broadcast_to_room(
            task_dto.roomId,
            AddTaskForRoomMessage(taskRoomId=task_dto.roomId, task=task_dto),
        )
        return {"success": True}
    except StaleTaskForRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.put("/update_task_for_room")
async def update_task_for_room(
    request: Request,
    task_dto: TaskForRoomDto,
    usecase: UpdateTaskForRoomUseCase = Depends(update_task_for_room_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_dto)
        await conn_repo.broadcast_to_room(
            task_dto.roomId,
            UpdateTaskForRoomMessage(taskRoomId=task_dto.roomId, task=task_dto),
        )
        return {"success": True}
    except StaleTaskForRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.delete("/delete_task_for_room")
async def delete_task_for_room(
    request: Request,
    task_for_room_id: str,
    room_id: str,
    version: int,
    usecase: DeleteTaskForRoomUseCase = Depends(delete_task_for_room_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_for_room_id, version)
        task_dto = TaskForRoomDto(
            id=task_for_room_id,
            roomId=room_id,
            taskName="",
            createdBy="",
            type=0,
            priority=0,
            hasDone=False,
            tags="",
            version=version,
            isDeleted=True,
        )
        await conn_repo.broadcast_to_room(
            room_id,
            DeleteTaskForRoomMessage(taskRoomId=room_id, task=task_dto),
        )
        return {"success": True}
    except StaleTaskForRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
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
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(assignment_dto)
        await conn_repo.broadcast_to_room(
            assignment_dto.roomId,
            AssignTaskMessage(
                taskRoomId=assignment_dto.roomId, assignment=assignment_dto
            ),
        )
        return {"success": True}
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.delete("/remove_task_assignment")
async def remove_task_assignment(
    request: Request,
    room_id: str,
    task_for_room_id: str,
    assignee_id: str,
    usecase: RemoveTaskAssignmentUseCase = Depends(remove_task_assignment_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(room_id, task_for_room_id, assignee_id)
        await conn_repo.broadcast_to_room(
            room_id,
            UnassignTaskMessage(
                taskRoomId=room_id,
                roomId=room_id,
                taskForRoomId=task_for_room_id,
                assigneeId=assignee_id,
            ),
        )
        return {"success": True}
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_router.post("/add_task_room_member")
async def add_task_room_member(
    request: Request,
    member_dto: TaskRoomMemberDto,
    usecase: AddTaskRoomMemberUseCase = Depends(add_task_room_member_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(member_dto)
        await conn_repo.broadcast_to_room(
            member_dto.taskRoomId,
            AddMemberToRoomMessage(
                taskRoomId=member_dto.taskRoomId, member=member_dto
            ),
        )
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
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(member_id, task_room_id, version)
        member_dto = TaskRoomMemberDto(
            memberId=member_id, taskRoomId=task_room_id, version=version
        )
        await conn_repo.broadcast_to_room(
            task_room_id,
            RemoveMemberMessage(taskRoomId=task_room_id, member=member_dto),
        )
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
