import React from 'react'

const TYPE_LABELS = {
  consultation: 'General Consultation (30m)',
  followup: 'Follow-up Visit (15m)',
  physical: 'Physical Exam (45m)',
  specialist: 'Specialist Consultation (60m)',
}

export default function AppointmentConfirmation({ booking }) {
  if (!booking) return null
  const details = booking.details || booking
  const patient = details.patient || {}
  const typeLabel = TYPE_LABELS[details.appointment_type] || details.appointment_type || 'Consultation'

  return (
    <div className="confirmation-card" data-testid="appointment-confirmation">
      <div className="confirmation-header">
        <div className="confirmation-badge">
          <span className="confirmation-check" aria-hidden="true">✓</span>
          <span>Appointment Confirmed</span>
        </div>
        {booking.confirmation_code && (
          <span className="confirmation-code">{booking.confirmation_code}</span>
        )}
      </div>
      <div className="confirmation-grid">
        <div className="confirmation-item">
          <span className="confirmation-label">Visit Type</span>
          <span className="confirmation-value">{typeLabel}</span>
        </div>
        <div className="confirmation-item">
          <span className="confirmation-label">Date &amp; Time</span>
          <span className="confirmation-value mono">
            {details.date} · {details.start_time}
            {details.end_time ? `–${details.end_time}` : ''}
          </span>
        </div>
        <div className="confirmation-item">
          <span className="confirmation-label">Patient</span>
          <span className="confirmation-value">{patient.name || 'Patient'}</span>
        </div>
        <div className="confirmation-item">
          <span className="confirmation-label">Contact</span>
          <span className="confirmation-value mono">
            {patient.email || '—'}
            {patient.phone ? ` · ${patient.phone}` : ''}
          </span>
        </div>
      </div>
      {booking.booking_id && (
        <div className="confirmation-footer">
          Booking ID: <span className="mono">{booking.booking_id}</span>
        </div>
      )}
    </div>
  )
}
