from pydantic import BaseModel
from typing import Optional, List

class GetDoctorsResponse(BaseModel):
    name: str

class GetPatientsResponse(BaseModel):
    name: str

class CreateAppointmentRequest(BaseModel):
    doctor_id: int
    patient_id: int

class CreateAppointmentResponse(BaseModel):
    id: int
