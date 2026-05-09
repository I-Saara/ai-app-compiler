from fastapi import APIRouter, Depends, HTTPException
from . import schemas, models

router = APIRouter()

@router.get('/doctors', response_model=schemas.GetDoctorsResponse)
def get_doctors():
    # TODO: Implement list logic for Doctor
    pass

@router.get('/patients', response_model=schemas.GetPatientsResponse)
def get_patients():
    # TODO: Implement list logic for Patient
    pass

@router.post('/appointments', response_model=schemas.CreateAppointmentResponse)
def create_appointment(payload: schemas.CreateAppointmentRequest):
    # TODO: Implement create logic for Appointment
    pass
