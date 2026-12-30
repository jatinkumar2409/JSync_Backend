from pydantic import BaseModel, Field


class SaveFcmTokenRequestDto(BaseModel):
    fcmToken: str = Field(..., min_length=1)
    device_id: str = Field(..., min_length=1)


class FcmTokenDto(BaseModel):
    fcmToken: str
    deviceId: str
    userId: str
    createdAt: int
    updatedAt: int

    @classmethod
    def from_model(cls, model):
        if model is None:
            return None
        return cls(
            fcmToken=model.fcm_token,
            deviceId=model.device_id,
            userId=model.user_id,
            createdAt=int(model.created_at.timestamp() * 1000)
            if model.created_at
            else 0,
            updatedAt=int(model.updated_at.timestamp() * 1000)
            if model.updated_at
            else 0,
        )
