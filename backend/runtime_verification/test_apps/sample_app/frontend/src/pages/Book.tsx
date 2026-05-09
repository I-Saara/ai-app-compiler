import React from 'react';
import AppointmentForm from '../components/AppointmentForm';

export default function BookPage() {
  return (
    <div className='container mx-auto p-4'>
      <h1 className='text-2xl font-bold mb-4'>Book Appointment</h1>
      <AppointmentForm />
    </div>
  );
}