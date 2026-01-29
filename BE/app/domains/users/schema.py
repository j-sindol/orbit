from pydantic import BaseModel, Field


class DeviceLinkRequest(BaseModel):
    serial_no: str = Field(..., min_length=1)


class DeviceLinkResponse(BaseModel):
    device_id: int
    serial_no: str
