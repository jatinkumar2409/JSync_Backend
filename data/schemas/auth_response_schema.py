from pydantic import BaseModel

from data.schemas.sync_schema import UnifiedSyncDataDto


class SignInResponseDto(BaseModel):
    accessToken: str
    refreshToken: str
    userId: str
    syncData: UnifiedSyncDataDto
