from fastapi import APIRouter, Depends, HTTPException, Request

from data.helpers.exceptions import TokenExpiredException, UseCaseException
from data.helpers.jwt_auth import verify_token
from data.schemas.sync_schema import PersonalSyncDataDto, RoomSyncDataDto
from domain.usecases.tasks.SyncPersonalDataUseCase import SyncPersonalDataUseCase
from domain.usecases.tasks.SyncRoomDataUseCase import SyncRoomDataUseCase
from presentation.deps.dependencies import (
    sync_personal_data_use_case,
    sync_room_data_use_case,
)

sync_router = APIRouter()


@sync_router.get("/sync_personal_data", response_model=PersonalSyncDataDto)
async def sync_personal_data(
    request: Request,
    after_seq: int = 0,
    usecase: SyncPersonalDataUseCase = Depends(sync_personal_data_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        return await usecase.execute(user_id=user_id, after_seq=after_seq)
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@sync_router.get("/sync_room_data", response_model=RoomSyncDataDto)
async def sync_room_data(
    request: Request,
    after_seq: int = 0,
    usecase: SyncRoomDataUseCase = Depends(sync_room_data_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        return await usecase.execute(user_id=user_id, after_seq=after_seq)
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except UseCaseException as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
