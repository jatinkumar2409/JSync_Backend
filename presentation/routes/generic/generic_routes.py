import logging

from fastapi import APIRouter, HTTPException, Request

from data.helpers.generics import rotate_token
from data.helpers.jwt_auth import verify_token

logger = logging.getLogger(__name__)

gen_router = APIRouter()


@gen_router.api_route("/", methods=["GET", "HEAD"])
async def test():
    return {"message": "connected"}


@gen_router.get("/refresh_token")
async def refresh_token_route(request: Request):
    ref_token_with_scheme = request.headers.get("Authorization")
    try:
        new_token = await rotate_token(ref_token_with_scheme)
        return {"new_token": new_token}
    except Exception as e:
        logger.exception("Token rotation failed")
        raise HTTPException(status_code=500, detail=str(e))


@gen_router.get("/get_session")
async def get_session(request: Request):
    try:
        ref_token = request.headers.get("Authorization")
        if not ref_token:
            raise HTTPException(status_code=404, detail="session not found")
        user = verify_token(token_with_scheme=ref_token, token_type="refresh")
        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Get session failed")
        raise HTTPException(status_code=500, detail=str(e))

