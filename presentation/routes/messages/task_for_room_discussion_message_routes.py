from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder

from data.helpers.exceptions import (
    StaleVersionException,
    TokenExpiredException,
    UseCaseException,
)
from data.helpers.jwt_auth import verify_token
from data.schemas.task_for_room_discussion_message_schema import (
    TaskForRoomDiscussionMessageDto,
)
from domain.usecases.tasks.task_for_room_discussion_messages.AddTaskForRoomDiscussionMessageUseCase import (
    AddTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_for_room_discussion_messages.DeleteTaskForRoomDiscussionMessageUseCase import (
    DeleteTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_for_room_discussion_messages.UpdateTaskForRoomDiscussionMessageUseCase import (
    UpdateTaskForRoomDiscussionMessageUseCase,
)
from presentation.deps.dependencies import (
    add_task_for_room_discussion_message_use_case,
    delete_task_for_room_discussion_message_use_case,
    update_task_for_room_discussion_message_use_case,
)

task_for_room_discussion_message_router = APIRouter()


@task_for_room_discussion_message_router.post(
    "/add_task_for_room_discussion_message"
)
async def add_task_for_room_discussion_message(
    request: Request,
    discussion_dto: TaskForRoomDiscussionMessageDto,
    usecase: AddTaskForRoomDiscussionMessageUseCase = Depends(
        add_task_for_room_discussion_message_use_case
    ),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(discussion_dto, user_id=payload["id"])
        return {"success": True}
    except StaleVersionException as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_discussion_message_router.put(
    "/update_task_for_room_discussion_message"
)
async def update_task_for_room_discussion_message(
    request: Request,
    discussion_dto: TaskForRoomDiscussionMessageDto,
    usecase: UpdateTaskForRoomDiscussionMessageUseCase = Depends(
        update_task_for_room_discussion_message_use_case
    ),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(discussion_dto, user_id=payload["id"])
        return {"success": True}
    except StaleVersionException as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@task_for_room_discussion_message_router.delete(
    "/delete_task_for_room_discussion_message"
)
async def delete_task_for_room_discussion_message(
    request: Request,
    id: str,
    version: int,
    usecase: DeleteTaskForRoomDiscussionMessageUseCase = Depends(
        delete_task_for_room_discussion_message_use_case
    ),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        await usecase.execute(
            message_id=id, expected_version=version, user_id=user_id
        )
        return {"success": True}
    except StaleVersionException as e:
        raise HTTPException(
            status_code=409,
            detail={"error": str(e), "data": jsonable_encoder(e.data)},
        )
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
