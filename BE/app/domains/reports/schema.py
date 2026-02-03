from pydantic import BaseModel


class ReportRead(BaseModel):
    report_text: str

    class Config:
        from_attributes = True
