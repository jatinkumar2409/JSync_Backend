import logging

from fastapi import FastAPI, APIRouter, Depends, Body, HTTPException , Request, Response
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)

from data.helpers.exceptions import (
    FcmTokenConflictException,
    TokenExpiredException,
    UseCaseException,
)
from data.helpers.jwt_auth import verify_token
from data.models.user_model import User
from data.models.verification_token_model import VerificationTokenIntent
from data.schemas.auth_response_schema import SignInResponseDto
from data.schemas.fcm_token_schema import SaveFcmTokenRequestDto
from data.schemas.user_schema import Sign_In_Request, Sign_Up_Request
from data.schemas.verification_schema import (
    ResetPasswordRequest,
    SendVerificationRequest,
    VerifyTokenAndSignUpRequest,
)
from domain.usecases.auth.DeleteFcmTokenUseCase import DeleteFcmTokenUseCase
from domain.usecases.auth.LogUserInUseCase import LogUserInUseCase
from domain.usecases.auth.RegisterUserUseCase import RegisterUserUseCase
from domain.usecases.auth.ResetPasswordUseCase import ResetPasswordUseCase
from domain.usecases.auth.SaveFcmTokenUseCase import SaveFcmTokenUseCase
from domain.usecases.tasks.SyncDataUseCase import SyncDataUseCase
from presentation.deps.dependencies import (
    delete_fcm_token_use_case,
    get_email_verification_service,
    get_auth_use_case,
    log_in_use_case,
    reset_password_use_case,
    save_fcm_token_use_case,
    sync_data_use_case,
)
from services.email_verification_service import EmailVerificationService

auth_router = APIRouter()


@auth_router.post("/send_verification")
async def send_verification(
    req: SendVerificationRequest = Body(...),
    service: EmailVerificationService = Depends(get_email_verification_service),
):
    try:
        await service.send_verification(email=req.email, intent=req.intent)
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@auth_router.post("/verify_token_and_sign_up")
async def verify_token_and_sign_up(
    req: VerifyTokenAndSignUpRequest = Body(...),
    service: EmailVerificationService = Depends(get_email_verification_service),
    usecase: RegisterUserUseCase = Depends(get_auth_use_case),
):
    email = await service.verify_token(
        req.token,
        VerificationTokenIntent.EMAIL_VERIFICATION,
    )
    if email is None:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")

    user = User(name=req.name, email=email, password=req.password, profile="")
    try:
        tokens = await usecase.execute(
            user,
            fcm_token=req.fcm_token,
            device_id=req.device_id,
        )
        return {
            "accessToken": tokens[0],
            "refreshToken": tokens[1],
            "userId": tokens[2],
        }
    except FcmTokenConflictException as e:
        raise HTTPException(status_code=409, detail={"message": str(e)})
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=e.args[0])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@auth_router.post("/verify_token_and_reset_password")
async def verify_token_and_reset_password(
    req: ResetPasswordRequest = Body(...),
    usecase: ResetPasswordUseCase = Depends(reset_password_use_case),
):
    try:
        await usecase.execute(req.token, req.new_password)
        return {"success": True}
    except UseCaseException as e:
        raise HTTPException(status_code=400, detail=e.args[0])


@auth_router.post("/sign_up")
async def sign_up(req : Sign_Up_Request = Body(...), usecase : RegisterUserUseCase = Depends(get_auth_use_case)):
   user = User(name = req.name , email=req.email , password=req.password, profile="")
   try:
       tokens = await usecase.execute(
           user,
           fcm_token=req.token,
           device_id=req.device_id,
       )
       return {
           "accessToken": tokens[0],
           "refreshToken": tokens[1],
           "userId": tokens[2]
       }
   except FcmTokenConflictException as e:
       raise HTTPException(status_code=409, detail={"message": str(e)})
   except Exception as e:
       logger.exception("Sign up failed")
       return HTTPException(status_code=500, detail=str(e))

@auth_router.post("/sign_in", response_model=SignInResponseDto)
async def sign_in(
    req: Sign_In_Request = Body(...),
    usecase: LogUserInUseCase = Depends(log_in_use_case),
    sync_usecase: SyncDataUseCase = Depends(sync_data_use_case),
) -> SignInResponseDto:
   try:
       tokens = await usecase.execute(
           req.email,
           req.password,
           fcm_token=req.token,
           device_id=req.device_id,
       )
       sync_data = await sync_usecase.execute(user_id=tokens[2], after_seq=0)
       return SignInResponseDto(
           accessToken=tokens[0],
           refreshToken=tokens[1],
           userId=tokens[2],
           syncData=sync_data,
       )
   except FcmTokenConflictException as e:
       raise HTTPException(status_code=409, detail={"message": str(e)})
   except UseCaseException as e:
       raise HTTPException(status_code=404, detail=e.args[0])
   except Exception as e:
       logger.exception("Sign in failed")
       raise HTTPException(status_code=500, detail=str(e))


@auth_router.post("/save_fcm_token")
async def save_fcm_token(
    request: Request,
    req: SaveFcmTokenRequestDto = Body(...),
    usecase: SaveFcmTokenUseCase = Depends(save_fcm_token_use_case),
):
    try:
        token = request.headers.get("Authorization")
        payload = verify_token(token_with_scheme=token, token_type="access")
        user_id = payload["id"]
        await usecase.execute(
            user_id=user_id,
            fcm_token=req.fcmToken,
            device_id=req.device_id,
        )
        return {"success": True}
    except FcmTokenConflictException as e:
        raise HTTPException(status_code=409, detail={"message": str(e)})
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@auth_router.delete("/delete_fcm_token")
async def delete_fcm_token(
    request: Request,
    fcm_token: str,
    usecase: DeleteFcmTokenUseCase = Depends(delete_fcm_token_use_case),
):
    try:
        token = request.headers.get("Authorization")
        verify_token(token_with_scheme=token, token_type="access")
        await usecase.execute(fcm_token=fcm_token)
        return {"success": True}
    except TokenExpiredException as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



