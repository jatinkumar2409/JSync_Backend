from typing import Optional

from pydantic import BaseModel


class User_Schema(BaseModel):
    id: str
    name: str
    email: str
    profile: Optional[str] = None


class Sign_Up_Request(BaseModel):
    name: str
    email: str
    password: str
    token: Optional[str] = None


class Sign_In_Request(BaseModel):
    email: str
    password: str
    token: Optional[str] = None
