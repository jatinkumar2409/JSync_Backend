from pydantic import BaseModel


class TaskRoomSettingsDto(BaseModel):
    allowMembersToCreateTasks: bool = False
    allowMembersToAssignTasks: bool = False
    version: int = 1

    @classmethod
    def from_model(cls, settings):
        if settings is None:
            return cls()
        return cls(
            allowMembersToCreateTasks=settings.allow_members_to_create_tasks,
            allowMembersToAssignTasks=settings.allow_members_to_assign_tasks,
            version=settings.version,
        )
