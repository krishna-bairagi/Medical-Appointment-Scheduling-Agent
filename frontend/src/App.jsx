import React, { useState, useEffect, useCallback } from 'react'
import ChatInterface from './components/ChatInterface.jsx'

const APPOINTMENT_TYPES = [
  { value: 'consultation', label: 'Consult · 30m' },
  { value: 'followup', label: 'Follow-up · 15m' },
  { value: 'physical', label: 'Physical · 45m' },
  { value: 'specialist', label: 'Specialist · 60m' },
]

const PHASES = [
  { id: 'understand', step: '1', label: 'Visit Needs' },
  { id: 'recommend', step: '2', label: 'Date & Time' },
  { id: 'confirm', step: '3', label: 'Confirm' },
]

export default function App() {
  const [health, setHealth] = useState({ status: 'checking', llm_mode: 'deterministic' })
  const [clinicInfo, setClinicInfo] = useState(null)
  const [dates, setDates] = useState(['2024-01-15', '2024-01-16', '2024-01-17', '2024-01-18', '2024-01-19'])
  const [selectedDate, setSelectedDate] = useState('2024-01-17')
  const [selectedType, setSelectedType] = useState('consultation')
  const [timeOfDay, setTimeOfDay] = useState('')
  const [slots, setSlots] = useState([])
  const [loadingSlots, setLoadingSlots] = useState(false)
  const [agentState, setAgentState] = useState(null)
  const [externalPrompt, setExternalPrompt] = useState(null)
  const [refreshTick, setRefreshTick] = useState(0)

  useEffect(() => {
    let active = true
    fetch('/api/health')
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (active && data) setHealth(data)
      })
      .catch(() => {
        if (active) setHealth({ status: 'offline', llm_mode: 'deterministic' })
      })

    fetch('/api/clinic-info')
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (active && data) setClinicInfo(data)
      })
      .catch(() => {})

    fetch('/api/schedule/dates')
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (active && data?.dates?.length) {
          setDates(data.dates)
          if (!data.dates.includes('2024-01-17')) {
            setSelectedDate(data.dates[0])
          }
        }
      })
      .catch(() => {})

    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true
    setLoadingSlots(true)
    const params = new URLSearchParams({
      date: selectedDate,
      appointment_type: selectedType,
    })
    if (timeOfDay) {
      params.set('time_of_day', timeOfDay)
    }
    fetch(`/api/calendly/availability?${params.toString()}`)
      .then((r) => (r.ok ? r.json() : { available_slots: [] }))
      .then((data) => {
        if (active) setSlots(data.available_slots || [])
      })
      .catch(() => {
        if (active) setSlots([])
      })
      .finally(() => {
        if (active) setLoadingSlots(false)
      })

    return () => {
      active = false
    }
  }, [selectedDate, selectedType, timeOfDay, refreshTick])

  const handleBookingConfirmed = useCallback(() => {
    setRefreshTick((t) => t + 1)
  }, [])

  const handleSlotPick = (slot) => {
    setExternalPrompt(
      `I would like to book a ${selectedType} on ${selectedDate} at ${slot.start_time}`
    )
  }

  const currentPhase = agentState?.phase || 'understand'
  const phaseIndex = PHASES.findIndex((p) => p.id === currentPhase)

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-top">
          <div className="brand-group">
            <div className="brand-mark" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none">
                <path d="M9.5 4h5v5.5H20v5h-5.5V20h-5v-5.5H4v-5h5.5V4z" fill="currentColor" />
              </svg>
            </div>
            <div>
              <h1 className="brand">HealthCare Plus Scheduling Agent</h1>
              <p className="sub">Intelligent medical appointment booking &amp; clinic FAQ assistant</p>
            </div>
          </div>
          <div className="status-pills">
            <span className={`status-pill ${health.status === 'ok' ? 'online' : ''}`}>
              <span className="status-dot" />
              {health.status === 'ok' ? 'API Online' : 'Connecting…'}
            </span>
            <span className="status-pill subtle">
              RAG · TF-IDF
            </span>
          </div>
        </div>
      </header>

      <main className="workspace-grid">
        <section className="card chat-panel" aria-label="Scheduling conversation">
          <ChatInterface
            onStateChange={setAgentState}
            externalPrompt={externalPrompt}
            onExternalPromptConsumed={() => setExternalPrompt(null)}
            onBookingConfirmed={handleBookingConfirmed}
          />
        </section>

        <aside className="sidebar" aria-label="Availability and clinic information">
          <div className="card side-card">
            <h3 className="side-title">Booking Progress</h3>
            <div className="stepper">
              {PHASES.map((phase, idx) => {
                const isDone = idx < phaseIndex || Boolean(agentState?.last_booking && phaseIndex === 0)
                const isActive = idx === phaseIndex
                return (
                  <div
                    key={phase.id}
                    className={`step-item ${isActive ? 'active' : ''} ${isDone ? 'done' : ''}`}
                  >
                    <span className="step-num">{isDone ? '✓' : phase.step}</span>
                    <span className="step-label">{phase.label}</span>
                  </div>
                )
              })}
            </div>
            <div className="state-summary">
              <div className="state-row">
                <span>Visit Type</span>
                <strong className="mono">{agentState?.appointment_type || 'Not selected'}</strong>
              </div>
              <div className="state-row">
                <span>Date</span>
                <strong className="mono">{agentState?.preferences?.date || 'Flexible'}</strong>
              </div>
              <div className="state-row">
                <span>Selected Slot</span>
                <strong className="mono">
                  {agentState?.selected_slot
                    || (agentState?.last_booking?.details?.start_time
                      ? `${agentState.last_booking.details.start_time} ✓`
                      : 'Pending')}
                </strong>
              </div>
            </div>
          </div>

          <div className="card side-card">
            <div className="side-header-row">
              <h3 className="side-title">Live Availability</h3>
              <span className="slot-count mono">{slots.length} open</span>
            </div>
            <div className="filter-grid">
              <label className="field">
                <span>Clinic Date</span>
                <select
                  aria-label="Clinic Date"
                  value={selectedDate}
                  onChange={(e) => setSelectedDate(e.target.value)}
                >
                  {dates.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </label>
              <label className="field">
                <span>Visit Type</span>
                <select
                  aria-label="Visit Type"
                  value={selectedType}
                  onChange={(e) => setSelectedType(e.target.value)}
                >
                  {APPOINTMENT_TYPES.map((t) => (
                    <option key={t.value} value={t.value}>{t.label}</option>
                  ))}
                </select>
              </label>
            </div>
            <div className="tod-toggle" role="group" aria-label="Time of day filter">
              {[
                { value: '', label: 'All Day' },
                { value: 'morning', label: 'Morning' },
                { value: 'afternoon', label: 'Afternoon' },
              ].map((opt) => (
                <button
                  key={opt.label}
                  type="button"
                  className={`tod-btn ${timeOfDay === opt.value ? 'active' : ''}`}
                  onClick={() => setTimeOfDay(opt.value)}
                >
                  {opt.label}
                </button>
              ))}
            </div>
            <div className="slot-grid">
              {loadingSlots ? (
                <div className="slots-placeholder">Loading open slots…</div>
              ) : slots.length === 0 ? (
                <div className="slots-placeholder">No open slots for this filter.</div>
              ) : (
                slots.slice(0, 8).map((slot) => (
                  <button
                    key={`${slot.start_time}-${slot.end_time}`}
                    type="button"
                    className="slot-chip mono"
                    onClick={() => handleSlotPick(slot)}
                    title={`Book ${selectedType} at ${slot.start_time}`}
                  >
                    {slot.start_time}
                  </button>
                ))
              )}
            </div>
            <p className="slot-hint">Click any open time to start booking in chat.</p>
          </div>

          <div className="card side-card">
            <h3 className="side-title">Clinic Quick Reference</h3>
            <dl className="clinic-facts">
              <div>
                <dt>Hours</dt>
                <dd>{clinicInfo?.['Clinic Details']?.Hours || 'Mon–Fri 8:00 AM–6:00 PM'}</dd>
              </div>
              <div>
                <dt>Location</dt>
                <dd>{clinicInfo?.['Clinic Details']?.Location || '123 Health St, Suite 200, New York, NY'}</dd>
              </div>
              <div>
                <dt>Insurance</dt>
                <dd>{clinicInfo?.['Insurance & Billing']?.['Accepted Providers'] || 'BCBS, Aetna, Cigna, UHC, Medicare'}</dd>
              </div>
              <div>
                <dt>Contact</dt>
                <dd className="mono">{clinicInfo?.Contact?.Phone || '+1-555-123-4567'}</dd>
              </div>
            </dl>
          </div>
        </aside>
      </main>
    </div>
  )
}
