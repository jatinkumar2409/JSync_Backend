from fastapi import APIRouter, Body, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from data.helpers.exceptions import (
    FcmTokenConflictException,
    TokenExpiredException,
    TokenValidationException,
    UseCaseException,
)
from data.helpers.jwt_auth import verify_token
from domain.usecases.auth.DeleteFcmTokenUseCase import DeleteFcmTokenUseCase
from domain.usecases.auth.SaveFcmTokenUseCase import SaveFcmTokenUseCase
from presentation.deps.dependencies import (
    delete_fcm_token_use_case,
    save_fcm_token_use_case,
)


class RotateNotificationTokenRequest(BaseModel):
    token: str = Field(..., min_length=1)
    device_id: str = Field(..., min_length=1)


class SignOutRequest(BaseModel):
    token: str = Field(..., min_length=1)


notification_token_router = APIRouter()


@notification_token_router.post("/rotate_notification_token")
async def rotate_notification_token(
    request: Request,
    body: RotateNotificationTokenRequest = Body(...),
    usecase: SaveFcmTokenUseCase = Depends(save_fcm_token_use_case),
):
    try:
        payload = verify_token(
            token_with_scheme=request.headers.get("Authorization"),
            token_type="access",
        )
        await usecase.execute(
            user_id=payload["id"],
            fcm_token=body.token,
            device_id=body.device_id,
        )
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except HTTPException as exc:
        raise HTTPException(status_code=401, detail=exc.detail) from exc
    except FcmTokenConflictException as exc:
        raise HTTPException(status_code=409, detail={"message": str(exc)}) from exc
    except UseCaseException as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@notification_token_router.post("/sign_out")
async def sign_out(
    request: Request,
    body: SignOutRequest = Body(...),
    usecase: DeleteFcmTokenUseCase = Depends(delete_fcm_token_use_case),
):
    try:
        verify_token(
            token_with_scheme=request.headers.get("Authorization"),
            token_type="access",
        )
        await usecase.execute(fcm_token=body.token)
        return {"success": True}
    except (TokenExpiredException, TokenValidationException) as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except HTTPException as exc:
        raise HTTPException(status_code=401, detail=exc.detail) from exc
    except UseCaseException as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
