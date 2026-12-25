from fastapi import APIRouter, Depends, HTTPException, Request

from data.helpers.exceptions import TokenExpiredException, UseCaseException
from data.helpers.jwt_auth import verify_token
from data.schemas.sync_schema import UnifiedSyncDataDto
from domain.usecases.tasks.SyncDataUseCase import SyncDataUseCase
from presentation.deps.dependencies import sync_data_use_case

sync_router = APIRouter()


@sync_router.get("/sync_data", response_model=UnifiedSyncDataDto)
async def sync_data(
    request: Request,
    after_seq: int = 0,
    usecase: SyncDataUseCase = Depends(sync_data_use_case),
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
