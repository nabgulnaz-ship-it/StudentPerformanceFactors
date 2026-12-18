from pydantic import BaseModel, Field

class StudentFeatures(BaseModel):
    hours_studied: float = Field(ge=0, le=60)
    attendance: float = Field(ge=0, le=100)
    sleep_hours: float = Field(ge=0, le=24)
    # ... остальные признаки, которые ждёт ваша модель

class PredictionResponse(BaseModel):
    student_id: str
    predicted_exam_score: float
    at_risk: bool
