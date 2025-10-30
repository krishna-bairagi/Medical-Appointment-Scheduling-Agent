import React from 'react'

export default function AppointmentConfirmation({ details }) {
  if (!details) return null
  return (
    <div style={{border: '1px solid #cce', padding: 12, borderRadius: 6, marginTop: 12}}>
      <h3>Appointment Confirmed</h3>
      <div>Date: {details.date}</div>
      <div>Time: {details.start_time}</div>
      <div>Type: {details.appointment_type}</div>
      <div>Patient: {details.patient?.name}</div>
    </div>
  )
}