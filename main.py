from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        initialize_firebase()
        print("Firebase initialized successfully")
    except Exception as exc:
        raise RuntimeError("Firebase initialization failed") from exc
    yield


app = FastAPI(lifespan=lifespan)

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


@app.get("/")
def read_root():
    return {"Hello": "World"}
