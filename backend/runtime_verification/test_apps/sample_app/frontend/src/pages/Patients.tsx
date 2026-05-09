import React from 'react';
import PatientTable from '../components/PatientTable';

export default function PatientsPage() {
  return (
    <div className='container mx-auto p-4'>
      <h1 className='text-2xl font-bold mb-4'>Patients List</h1>
      <PatientTable />
    </div>
  );
}