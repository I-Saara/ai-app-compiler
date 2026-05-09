import React from 'react';

export default function RegistrationForm() {
  return (
    <form className='p-4 border rounded'>
      <h2>RegistrationForm</h2>
      <div className='my-2'>
        <label>Email Address</label>
        <input type='email' name='email' required className='border p-1 w-full'/>
      </div>
      <button type='submit' className='bg-blue-500 text-white p-2 rounded'>Submit</button>
    </form>
  );
}