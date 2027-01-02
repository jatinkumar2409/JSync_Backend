import logging
import os
import sys
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config.firebase import initialize_firebase
from presentation.routes.auth.auth_routes import auth_router
from presentation.routes.account.account_routes import account_router
from presentation.routes.generic.generic_routes import gen_router
from presentation.routes.messages.task_for_room_discussion_message_routes import (
    task_for_room_discussion_message_router,
)
from presentation.routes.sync.sync_routes import sync_router
from presentation.routes.tasks.ask_ai_routes import ask_ai_router
from presentation.routes.tasks.task_completion_routes import task_completion_router
from presentation.routes.tasks.task_routes import task_router
from presentation.routes.tasks_for_room.task_completion_for_room_routes import (
    task_completion_for_room_router,
)
from presentation.routes.tasks_for_room.task_for_room_routes import task_for_room_router
from presentation.routes.token.rotate_notification_token import notification_token_router

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    stream=sys.stdout,
    force=True,
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        initialize_firebase()
        logger.info("Firebase initialized successfully")
    except Exception as exc:
        raise RuntimeError("Firebase initialization failed") from exc
    yield


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.perf_counter()
    client_ip = request.client.host if request.client else "-"
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.exception(
            "%s %s -> 500 (%.2fms) client=%s",
            request.method,
            request.url.path,
            duration_ms,
            client_ip,
        )
        raise

    duration_ms = (time.perf_counter() - start_time) * 1000
    logger.info(
        "%s %s -> %d (%.2fms) client=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        client_ip,
    )
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 409:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)

    if isinstance(exc.detail, dict) and set(exc.detail) == {"message"}:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)

    if isinstance(exc.detail, str):
        message = exc.detail
    else:
        message = str(exc.detail)
    return JSONResponse(status_code=exc.status_code, content={"message": message})


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    errors = exc.errors()
    message = errors[0]["msg"] if errors else "Invalid request"
    return JSONResponse(status_code=422, content={"message": message})

origins = [
    "http://localhost:3000",   # Next.js frontend
    "http://127.0.0.1:3000",
    "https://jolliest-deedra-hawkish.ngrok-free.dev",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,        # allowed domains
    allow_credentials=True,       # cookies / auth headers
    allow_methods=["*"],          # GET, POST, PUT, DELETE, etc.
    allow_headers=["*"],          # all headers
)

app.include_router(auth_router)
app.include_router(account_router)
app.include_router(task_router)
app.include_router(gen_router)
app.include_router(ask_ai_router)
app.include_router(task_completion_router)
app.include_router(task_for_room_router)
app.include_router(task_completion_for_room_router)
app.include_router(task_for_room_discussion_message_router)
app.include_router(sync_router)
app.include_router(notification_token_router)


@app.api_route("/", methods=["GET", "HEAD"])
def read_root():
    return {"Hello": "World"}
