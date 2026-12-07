from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder

from data.helpers.exceptions import (
    StaleTaskCompletionForRoom,
    TokenExpiredException,
    UseCaseException,
)
from data.helpers.jwt_auth import verify_token
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.websocket_message import (
    AddTaskCompletionForRoomMessage,
    DeleteTaskCompletionForRoomMessage,
)
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.usecases.tasks.task_completion_for_room.AddTaskCompletionForRoomUseCase import (
    AddTaskCompletionForRoomUseCase,
)
from domain.usecases.tasks.task_completion_for_room.DeleteTaskCompletionForRoomUseCase import (
    DeleteTaskCompletionForRoomUseCase,
)
from domain.usecases.tasks.task_completion_for_room.LoadTaskCompletionsForRoomUseCase import (
    LoadTaskCompletionsForRoomUseCase,
)
from presentation.deps.dependencies import (
    add_task_completion_for_room_use_case,
    delete_task_completion_for_room_use_case,
    get_task_completion_for_room_repo,
    get_task_completions_for_room_use_case,
    get_task_connection_repo,
)

task_completion_for_room_router = APIRouter()


@task_completion_for_room_router.post("/add_task_completion_for_room")
async def add_task_completion_for_room(
    request: Request,
    task_completion_dto: TaskCompletionForRoomDto,
    room_id: str,
    usecase: AddTaskCompletionForRoomUseCase = Depends(
        add_task_completion_for_room_use_case
    ),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(task_completion_dto)
        await conn_repo.broadcast_to_room(
            room_id,
            AddTaskCompletionForRoomMessage(
                taskRoomId=room_id, taskCompletion=task_completion_dto
            ),
        )
        return {"success": True}
    except StaleTaskCompletionForRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_completion_for_room_router.delete("/delete_task_completion_for_room")
async def delete_task_completion_for_room(
    request: Request,
    id: str,
    room_id: str,
    version: int,
    usecase: DeleteTaskCompletionForRoomUseCase = Depends(
        delete_task_completion_for_room_use_case
    ),
    conn_repo: ConnectionRepository = Depends(get_task_connection_repo),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(id, version)
        tc_dto = TaskCompletionForRoomDto(
            id=id,
            taskId="",
            completionDate=0,
            completedBy="",
            isDeleted=True,
            version=version,
        )
        await conn_repo.broadcast_to_room(
            room_id,
            DeleteTaskCompletionForRoomMessage(
                taskRoomId=room_id, taskCompletion=tc_dto
            ),
        )
        return {"success": True}
    except StaleTaskCompletionForRoom as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_completion_for_room_router.get(
    "/load_task_completions_for_room", response_model=list[TaskCompletionForRoomDto]
)
async def load_task_completions_for_room(
    request: Request,
    room_id: str,
    start: int,
    end: int,
    usecase: LoadTaskCompletionsForRoomUseCase = Depends(
        get_task_completions_for_room_use_case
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
