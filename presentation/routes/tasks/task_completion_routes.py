from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder

from data.helpers.exceptions import (
    StaleTaskCompletion,
    TokenExpiredException,
    UseCaseException,
)
from data.helpers.jwt_auth import verify_token
from data.schemas.task_completion_schema import TaskCompletionDto
from data.schemas.websocket_message import (
    DeleteTaskCompletionMessage,
    TaskCompletionMessage,
)
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.usecases.tasks.task_completions.AddTaskCompletionUseCase import (
    AddTaskCompletionUseCase,
)
from domain.usecases.tasks.task_completions.DeleteTaskCompletionUseCase import (
    DeleteTaskCompletionUseCase,
)
from domain.usecases.tasks.task_completions.LoadTaskCompletionsUseCase import (
    LoadTaskCompletions,
)
from presentation.deps.dependencies import (
    add_task_completion_use_case,
    delete_task_completion_use_case,
    get_task_completion_repo,
    get_task_completions_use_case,
    get_task_connection_repo,
)

task_completion_router = APIRouter()


@task_completion_router.post("/add_task_completion")
async def add_task_completion(
    request: Request,
    task_completion_dto: TaskCompletionDto,
    usecase: AddTaskCompletionUseCase = Depends(add_task_completion_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(payload["id"], task_completion_dto)
        return {"success": True}
    except StaleTaskCompletion as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_completion_router.delete("/delete_task_completion")
async def delete_task_completion(
    request: Request,
    task_id: str,
    version: int,
    usecase: DeleteTaskCompletionUseCase = Depends(
        delete_task_completion_use_case
    ),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(payload["id"], task_id, version)
        return {"success": True}
    except StaleTaskCompletion as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_completion_router.get(
    "/load_task_completions", response_model=list[TaskCompletionDto]
)
async def load_task_completions(
    request: Request,
    start_of_day: int,
    end_of_day: int,
    usecase: LoadTaskCompletions = Depends(get_task_completions_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        return await usecase.execute(
            start_of_day=start_of_day, end_of_day=end_of_day, user_id=user_id
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
