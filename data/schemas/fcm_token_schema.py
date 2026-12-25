from pydantic import BaseModel


class SaveFcmTokenRequestDto(BaseModel):
    fcmToken: str


class FcmTokenDto(BaseModel):
    fcmToken: str
    userId: str
    createdAt: int
    updatedAt: int

    @classmethod
    def from_model(cls, model):
        if model is None:
            return None
        return cls(
            fcmToken=model.fcm_token,
            userId=model.user_id,
            createdAt=int(model.created_at.timestamp() * 1000)
            if model.created_at
            else 0,
            updatedAt=int(model.updated_at.timestamp() * 1000)
            if model.updated_at
            else 0,
        )
