from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel

from data.helpers.exceptions import (
    TokenExpiredException,
    TokenValidationException,
    UseCaseException,
)
from data.helpers.jwt_auth import verify_token
from domain.usecases.auth.ChangeProfileUseCase import ChangeProfileUseCase
from presentation.deps.dependencies import change_profile_use_case, get_user_repo


account_router = APIRouter(prefix="/account")


class ChangeNameRequest(BaseModel):
    name: str


@account_router.patch("/profile")
async def change_profile(
    request: Request,
    image: UploadFile = File(...),
    usecase: ChangeProfileUseCase = Depends(change_profile_use_case),
):
    try:
        payload = verify_token(
            token_with_scheme=request.headers.get("Authorization"),
            token_type="access",
        )
        user_id = payload["id"]

        if not image.content_type or not image.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="A valid image file is required")

        image_bytes = await image.read()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="Image file cannot be empty")

        profile_url = await usecase.execute(user_id, bytearray(image_bytes))
        return {"profileUrl": profile_url}
    except TokenExpiredException as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except TokenValidationException as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except HTTPException:
        raise
    except UseCaseException as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@account_router.patch("/name")
async def change_name(
    request: Request,
    body: ChangeNameRequest,
    user_repo=Depends(get_user_repo),
):
    try:
        payload = verify_token(
            token_with_scheme=request.headers.get("Authorization"),
            token_type="access",
        )
        user_id = payload["id"]

        trimmed_name = body.name.strip()
        if len(trimmed_name) < 2:
            raise HTTPException(
                status_code=400,
                detail="Name must be at least 2 characters long",
            )

        await user_repo.update_name(user_id, trimmed_name)
        return {"success": True}
    except TokenExpiredException as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except TokenValidationException as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))