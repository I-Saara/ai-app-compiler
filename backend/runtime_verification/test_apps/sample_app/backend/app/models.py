from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class Doctor(Base):
    __tablename__ = 'doctor'
    id = Column(Integer, primary_key=True, index=True, unique=True, nullable=False)
    name = Column(String, nullable=False)

class Patient(Base):
    __tablename__ = 'patient'
    id = Column(Integer, primary_key=True, index=True, unique=True, nullable=False)
    name = Column(String, nullable=False)

class Appointment(Base):
    __tablename__ = 'appointment'
    id = Column(Integer, primary_key=True, index=True, unique=True, nullable=False)
    doctor_id = Column(Integer, ForeignKey('doctor.id'), index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey('patient.id'), index=True, nullable=False)

class MedicalRecord(Base):
    __tablename__ = 'medicalrecord'
    id = Column(Integer, primary_key=True, index=True, unique=True, nullable=False)
    patient_id = Column(Integer, ForeignKey('patient.id'), index=True, nullable=False)
