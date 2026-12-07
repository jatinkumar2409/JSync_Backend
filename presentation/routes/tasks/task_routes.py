import traceback

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket
from fastapi.encoders import jsonable_encoder
from starlette.websockets import WebSocketDisconnect

from data.helpers.exceptions import (
    StaleTask,
    TokenExpiredException,
    UseCaseException,
    WebsocketException,
)
from data.helpers.jwt_auth import verify_token
from data.schemas.task_schema import TaskDTO
from data.schemas.websocket_message import (
    DeleteTaskMessage,
    ErrorMessage,
    TaskMessage,
    UpdateTaskMessage,
)
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRepository import TaskRepository
from domain.usecases.tasks.AddTaskUseCase import AddTaskUseCase
from domain.usecases.tasks.DeleteTaskUseCase import DeleteTaskUseCase
from domain.usecases.tasks.GetTasksUseCase import GetTasksUseCase
from domain.usecases.tasks.UpdateTaskUseCase import UpdateTaskUseCase
from domain.usecases.tasks.task_completion_for_room.AddTaskCompletionForRoomUseCase import (
    AddTaskCompletionForRoomUseCase,
)
from domain.usecases.tasks.task_completion_for_room.DeleteTaskCompletionForRoomUseCase import (
    DeleteTaskCompletionForRoomUseCase,
)
from domain.usecases.tasks.task_completions.AddTaskCompletionUseCase import (
    AddTaskCompletionUseCase,
)
from domain.usecases.tasks.task_completions.DeleteTaskCompletionUseCase import (
    DeleteTaskCompletionUseCase,
)
from domain.usecases.tasks.task_for_room.AddTaskForRoomUseCase import (
    AddTaskForRoomUseCase,
)
from domain.usecases.tasks.task_for_room.DeleteTaskForRoomUseCase import (
    DeleteTaskForRoomUseCase,
)
from domain.usecases.tasks.task_for_room.UpdateTaskForRoomUseCase import (
    UpdateTaskForRoomUseCase,
)
from domain.usecases.tasks.task_room.AssignUserToTaskUseCase import (
    AssignUserToTaskUseCase,
)
from domain.usecases.tasks.task_room.RemoveTaskAssignmentUseCase import (
    RemoveTaskAssignmentUseCase,
)
from domain.usecases.tasks.task_room.UpdateTaskRoomUseCase import UpdateTaskRoomUseCase
from domain.usecases.tasks.task_room.ValidateRoomAdminAndGetMembersUseCase import (
    ValidateRoomAdminAndGetMembersUseCase,
)
from domain.usecases.tasks.task_room_members.AddTaskRoomMemberUseCase import (
    AddTaskRoomMemberUseCase,
)
from domain.usecases.tasks.task_room_members.RemoveTaskRoomMemberUseCase import (
    RemoveTaskRoomMemberUseCase,
)
from presentation.deps.dependencies import (
    add_task_completion_for_room_use_case,
    add_task_completion_use_case,
    add_task_for_room_use_case,
    add_task_room_member_use_case,
    add_task_use_case,
    assign_user_to_task_use_case,
    delete_task_completion_for_room_use_case,
    delete_task_completion_use_case,
    delete_task_for_room_use_case,
    delete_task_use_case,
    get_task_connection_repo,
    get_task_repo,
    get_tasks_use_case,
    remove_task_assignment_use_case,
    remove_task_room_member_use_case,
    update_task_for_room_use_case,
    update_task_room_use_case,
    update_task_use_case,
    validate_room_admin_and_get_members_use_case,
)

task_router = APIRouter()


@task_router.post("/add_task")
async def add_task(
    request: Request,
    task_dto: TaskDTO,
    usecase: AddTaskUseCase = Depends(add_task_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_dto)
        await conn_repo.broadcast_to_user(payload["id"], TaskMessage(task=task_dto))
        return {"success": True}
    except StaleTask as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except UseCaseException as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_router.get("/get_tasks", response_model=list[TaskDTO])
async def get_tasks(
    request: Request, usecase: GetTasksUseCase = Depends(get_tasks_use_case)
):
    try:
        token = request.headers.get("Authorization")
        print(f"token is {token}")
        user = verify_token(token_with_scheme=token, token_type="access")
        if not user:
            raise TokenExpiredException()
        return await usecase.execute(user["id"])
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@task_router.put("/update_task")
async def update_task(
    request: Request,
    task_dto: TaskDTO,
    usecase: UpdateTaskUseCase = Depends(update_task_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_dto)
        await conn_repo.broadcast_to_user(
            payload["id"], UpdateTaskMessage(task=task_dto)
        )
        return {"success": True}
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except StaleTask as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_router.delete("/delete_task")
async def delete_task(
    request: Request,
    task_id: str,
    version: int,
    usecase: DeleteTaskUseCase = Depends(delete_task_use_case),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_id, version)
        task_dto = TaskDTO(
            id=task_id,
            taskName="",
            userId=payload["id"],
            type=0,
            priority=0,
            tags="",
            version=version,
            isDeleted=True,
        )
        await conn_repo.broadcast_to_user(
            payload["id"], DeleteTaskMessage(task=task_dto)
        )
        return {"success": True}
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except StaleTask as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except Exception as e:
        print(str(e))
        raise HTTPException(status_code=500, detail=str(e))


@task_router.websocket("/ws/tasks")
async def manage_tasks_websocket(
    websocket: WebSocket,
    repo: ConnectionRepository = Depends(get_task_connection_repo),
    add_task: AddTaskUseCase = Depends(add_task_use_case),
    update_task: UpdateTaskUseCase = Depends(update_task_use_case),
    delete_task: DeleteTaskUseCase = Depends(delete_task_use_case),
    add_task_completion: AddTaskCompletionUseCase = Depends(
        add_task_completion_use_case
    ),
    delete_task_completion: DeleteTaskCompletionUseCase = Depends(
        delete_task_completion_use_case
    ),
    validate_room_admin_and_get_members: ValidateRoomAdminAndGetMembersUseCase = Depends(
        validate_room_admin_and_get_members_use_case
    ),
    add_task_for_room: AddTaskForRoomUseCase = Depends(add_task_for_room_use_case),
    update_task_for_room: UpdateTaskForRoomUseCase = Depends(
        update_task_for_room_use_case
    ),
    delete_task_for_room: DeleteTaskForRoomUseCase = Depends(
        delete_task_for_room_use_case
    ),
    add_task_completion_for_room: AddTaskCompletionForRoomUseCase = Depends(
        add_task_completion_for_room_use_case
    ),
    delete_task_completion_for_room: DeleteTaskCompletionForRoomUseCase = Depends(
        delete_task_completion_for_room_use_case
    ),
    assign_user_to_task: AssignUserToTaskUseCase = Depends(
        assign_user_to_task_use_case
    ),
    remove_task_assignment: RemoveTaskAssignmentUseCase = Depends(
        remove_task_assignment_use_case
    ),
    add_task_room_member: AddTaskRoomMemberUseCase = Depends(
        add_task_room_member_use_case
    ),
    remove_task_room_member: RemoveTaskRoomMemberUseCase = Depends(
        remove_task_room_member_use_case
    ),
    update_task_room: UpdateTaskRoomUseCase = Depends(update_task_room_use_case),
):
    user_id = None
    try:
        print("WebSocket connection request received", flush=True)
        await websocket.accept()
        print("Websocket connecting ...")
        user_id = await repo.validate_connection(websocket)
        if not user_id:
            await repo.disconnect(user_id, websocket)

        print("Websocket connected ...")
        await repo.connect(user_id=user_id, websocket=websocket)
        while True:
            data = await websocket.receive_json()
            print("Receiving...")
            print(data)
            await repo.send_message(
                user_id=user_id,
                websocket=websocket,
                message=data,
                add_task_use_case=add_task,
                update_task_use_case=update_task,
                delete_task_use_case=delete_task,
                add_task_completion_use_case=add_task_completion,
                delete_task_completion_use_case=delete_task_completion,
                validate_room_admin_and_get_members_use_case=validate_room_admin_and_get_members,
                add_task_for_room_use_case=add_task_for_room,
                update_task_for_room_use_case=update_task_for_room,
                delete_task_for_room_use_case=delete_task_for_room,
                add_task_completion_for_room_use_case=add_task_completion_for_room,
                delete_task_completion_for_room_use_case=delete_task_completion_for_room,
                assign_user_to_task_use_case=assign_user_to_task,
                remove_task_assignment_use_case=remove_task_assignment,
                add_task_room_member_use_case=add_task_room_member,
                remove_task_room_member_use_case=remove_task_room_member,
                update_task_room_use_case=update_task_room,
            )
    except TokenExpiredException as e:
        print("\n\n\n Token expired , closing the connection....")
        await websocket.send_json(
            ErrorMessage(error="TOKEN_EXPIRED").model_dump(mode="json")
        )
        await repo.disconnect(user_id, websocket)

    except WebSocketDisconnect as e:
        print("Exception at websocket disconnect is " + str(e))
        await repo.disconnect(user_id=user_id, websocket=websocket)

    except Exception as e:
        print("Exception at exception block is " + str(e))
        traceback.print_exc()
        await repo.disconnect(user_id=user_id, websocket=websocket)
        await websocket.close(code=1011)
