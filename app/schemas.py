from pydantic import BaseModel, Field
from .constants import STATUS_STORED, STATUS_DISCOVERED_NEW

class DeviceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    mac: str = Field(..., min_length=5, max_length=64)
    ip: str
    port: int = Field(22, ge=1, le=65535)
    username: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=1, max_length=255)

    # ✅ جديد: هل نستخدم المفتاح العام؟
    use_key_auth: bool = Field(default=True)

    status: str = Field(default=STATUS_STORED)

class CommandCreate(BaseModel):
    command: str = Field(..., min_length=1, max_length=4000)
