import React from 'react';
import DoctorTable from '../components/DoctorTable';

export default function DashboardPage() {
  return (
    <div className='container mx-auto p-4'>
      <h1 className='text-2xl font-bold mb-4'>Admin Dashboard</h1>
      <DoctorTable />
    </div>
  );
}