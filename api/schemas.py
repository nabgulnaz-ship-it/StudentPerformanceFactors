from pydantic import BaseModel, Field


class StudentFeatures(BaseModel):
    hours_studied: int = Field(ge=0, le=60)
    attendance: int = Field(ge=0, le=100)
    sleep_hours: int = Field(ge=0, le=12)
    previous_scores: int = Field(ge=0, le=100)
    tutoring_sessions: int = Field(ge=0, le=10)
    physical_activity: int = Field(ge=0, le=10)
    parental_involvement: str = Field(pattern="^(low|medium|high)$")
    access_to_resources: str = Field(pattern="^(low|medium|high)$")
    extracurricular_activities: str = Field(pattern="^(yes|no)$")
    motivation_level: str = Field(pattern="^(low|medium|high)$")
    internet_access: str = Field(pattern="^(yes|no)$")
    family_income: str = Field(pattern="^(low|medium|high)$")
    teacher_quality: str = Field(pattern="^(low|medium|high)$")
    school_type: str = Field(pattern="^(public|private)$")
    peer_influence: str = Field(pattern="^(negative|neutral|positive)$")
    learning_disabilities: str = Field(pattern="^(yes|no)$")
    parental_education_level: str = Field(pattern="^(high school|college|postgraduate)$")
    distance_from_home: str = Field(pattern="^(near|moderate|far)$")
    gender: str = Field(pattern="^(male|female)$")


class PredictionResponse(BaseModel):
    at_risk: bool
    risk_probability: float | None = None
    exam_score_pred: float | None = None
