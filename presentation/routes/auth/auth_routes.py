from fastapi import FastAPI, APIRouter, Depends, Body, HTTPException , Request, Response
from starlette.responses import JSONResponse

from data.helpers.exceptions import TokenExpiredException, UseCaseException
from data.helpers.jwt_auth import verify_token
from data.models.user_model import User
from data.schemas.fcm_token_schema import SaveFcmTokenRequestDto
from data.schemas.user_schema import Sign_In_Request, Sign_Up_Request
from domain.usecases.auth.DeleteFcmTokenUseCase import DeleteFcmTokenUseCase
from domain.usecases.auth.LogUserInUseCase import LogUserInUseCase
from domain.usecases.auth.RegisterUserUseCase import RegisterUserUseCase
from domain.usecases.auth.SaveFcmTokenUseCase import SaveFcmTokenUseCase
from presentation.deps.dependencies import (
    delete_fcm_token_use_case,
    get_auth_use_case,
    log_in_use_case,
    save_fcm_token_use_case,
)

auth_router = APIRouter()

@auth_router.post("/sign_up")
async def sign_up(req : Sign_Up_Request = Body(...), usecase : RegisterUserUseCase = Depends(get_auth_use_case)):
   user = User(name = req.name , email=req.email , password=req.password, profile="")
   try:
       tokens = await usecase.execute(user, fcm_token=req.token)
       return {
           "accessToken": tokens[0],
           "refreshToken": tokens[1],
           "userId": tokens[2]
       }
   except Exception as e:
       print(e)
       return HTTPException(status_code=500, detail=str(e))

@auth_router.post("/sign_in")
async def sign_in(req : Sign_In_Request = Body(...) ,  usecase : LogUserInUseCase = Depends(log_in_use_case)):
   try:
       tokens = await usecase.execute(req.email , req.password, fcm_token=req.token)
       print(tokens)
       return {
           "accessToken": tokens[0],
           "refreshToken": tokens[1],
           "userId": tokens[2]
       }
   except UseCaseException as e:
       raise HTTPException(status_code=404, detail=e.args[0])
   except Exception as e:
       print(e)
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
        await usecase.execute(user_id=user_id, fcm_token=req.fcmToken)
        return {"success": True}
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



