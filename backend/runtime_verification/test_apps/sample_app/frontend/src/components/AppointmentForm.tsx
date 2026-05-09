import React from 'react';

export default function AppointmentForm() {
  return (
    <form className='p-4 border rounded'>
      <h2>AppointmentForm</h2>
      <div className='my-2'>
        <label>Doctor ID</label>
        <input type='number' name='doctor_id' required className='border p-1 w-full'/>
      </div>
      <div className='my-2'>
        <label>Patient ID</label>
        <input type='number' name='patient_id' required className='border p-1 w-full'/>
      </div>
      <button type='submit' className='bg-blue-500 text-white p-2 rounded'>Submit</button>
    </form>
  );
}