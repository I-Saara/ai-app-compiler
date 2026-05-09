import React from 'react';
import RegistrationForm from '../components/RegistrationForm';

export default function SignupPage() {
  return (
    <div className='container mx-auto p-4'>
      <h1 className='text-2xl font-bold mb-4'>Create Account</h1>
      <RegistrationForm />
    </div>
  );
}