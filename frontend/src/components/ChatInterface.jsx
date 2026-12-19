import React, { useRef, useState, useEffect, useCallback } from 'react'
import AppointmentConfirmation from './AppointmentConfirmation.jsx'

const STORAGE_MESSAGES_KEY = 'med-agent-messages-v2'
const STORAGE_STATE_KEY = 'med-agent-state-v2'
const STORAGE_CONV_KEY = 'med-agent-conv-v2'

const QUICK_PROMPTS = [
  { label: 'Book Consultation', icon: '📅', text: 'I need a general consultation this week, afternoon' },
  { label: 'Accepted Insurance', icon: '🛡️', text: 'What insurance do you accept?' },
  { label: 'Clinic Hours', icon: '🕒', text: 'What are your clinic hours?' },
  { label: 'Parking & Location', icon: '📍', text: 'Where is the clinic located and is parking available?' },
  { label: 'Services Offered', icon: '🏥', text: 'What services do you offer?' },
]

function loadJson(key, fallback) {
  try {
    const raw = localStorage.getItem(key)
    return raw ? JSON.parse(raw) : fallback
  } catch {
    return fallback
  }
}

function generateConvId() {
  return `conv-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
}

export default function ChatInterface({ onStateChange, externalPrompt, onExternalPromptConsumed, onBookingConfirmed }) {
  const [messages, setMessages] = useState(() => loadJson(STORAGE_MESSAGES_KEY, []))
  const [agentState, setAgentState] = useState(() => loadJson(STORAGE_STATE_KEY, null))
  const [convId, setConvId] = useState(() => {
    const saved = localStorage.getItem(STORAGE_CONV_KEY)
    if (saved) return saved
    const created = generateConvId()
    localStorage.setItem(STORAGE_CONV_KEY, created)
    return created
  })
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const listRef = useRef(null)
  const stateRef = useRef(agentState)

  useEffect(() => {
    stateRef.current = agentState
    if (onStateChange) onStateChange(agentState)
    try {
      if (agentState) {
        localStorage.setItem(STORAGE_STATE_KEY, JSON.stringify(agentState))
      } else {
        localStorage.removeItem(STORAGE_STATE_KEY)
      }
    } catch {
      // ignore storage errors
    }
  }, [agentState, onStateChange])

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight
    }
  }, [messages, sending])

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_MESSAGES_KEY, JSON.stringify(messages))
    } catch {
      // ignore storage errors
    }
  }, [messages])

  const sendMessage = useCallback(async (overrideText) => {
    const text = (typeof overrideText === 'string' ? overrideText : input).trim()
    if (!text || sending) return

    const userMsg = { role: 'user', content: text }
    setMessages((prev) => [...prev, userMsg])
    if (typeof overrideText !== 'string') {
      setInput('')
    }
    setSending(true)

    try {
      const payload = {
        conversation_id: convId,
        message: text,
      }
      if (stateRef.current) {
        payload.state = stateRef.current
      }

      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`)
      }

      const data = await res.json()
      const prevBookingId = stateRef.current?.last_booking?.booking_id
      const nextBooking = data.state?.last_booking
      const isNewBooking = Boolean(nextBooking && nextBooking.booking_id !== prevBookingId)

      setAgentState(data.state || null)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: data.reply,
          booking: isNewBooking ? nextBooking : null,
        },
      ])

      if (isNewBooking && onBookingConfirmed) {
        onBookingConfirmed(nextBooking)
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: 'Sorry, I had trouble reaching the scheduling service. Please try again in a moment.',
        },
      ])
    } finally {
      setSending(false)
    }
  }, [convId, input, sending, onBookingConfirmed])

  useEffect(() => {
    if (externalPrompt && !sending) {
      sendMessage(externalPrompt)
      if (onExternalPromptConsumed) onExternalPromptConsumed()
    }
  }, [externalPrompt, sending, sendMessage, onExternalPromptConsumed])

  function onKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  function clearChat() {
    const freshId = generateConvId()
    setMessages([])
    setAgentState(null)
    setConvId(freshId)
    try {
      localStorage.removeItem(STORAGE_MESSAGES_KEY)
      localStorage.removeItem(STORAGE_STATE_KEY)
      localStorage.setItem(STORAGE_CONV_KEY, freshId)
    } catch {
      // ignore storage errors
    }
  }

  const suggestedSlots =
    agentState?.phase === 'confirm' &&
    !agentState?.selected_slot &&
    Array.isArray(agentState?.suggested_slots)
      ? agentState.suggested_slots
      : []

  return (
    <div className="chat">
      <div className="chat-toolbar">
        <div className="chat-toolbar-title">
          <span className="toolbar-icon" aria-hidden="true">🩺</span>
          <div>
            <h2>AI Care Coordinator</h2>
            <p>Conversational scheduling + clinic FAQ retrieval (TF-IDF RAG)</p>
          </div>
        </div>
        {messages.length > 0 && (
          <button type="button" className="btn-ghost" onClick={clearChat}>
            Reset Session
          </button>
        )}
      </div>

      <div className="chat-list" ref={listRef} role="log" aria-live="polite">
        {messages.length === 0 && (
          <div className="chat-empty">
            <div className="chat-empty-badge">Ready to assist</div>
            <div className="chat-empty-heading">
              How can we help with your visit today?
            </div>
            <div className="chat-empty-text">
              Schedule a consultation, follow-up, physical, or specialist appointment — or ask about insurance, hours, parking, and visit prep at any point.
            </div>
            <div className="chat-empty-actions">
              {QUICK_PROMPTS.map((q) => (
                <button
                  key={q.label}
                  type="button"
                  className="chip"
                  disabled={sending}
                  onClick={() => sendMessage(q.text)}
                >
                  <span aria-hidden="true">{q.icon}</span>
                  <span>{q.label}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`bubble-container ${m.role}`}>
            <div className="avatar" aria-hidden="true">
              {m.role === 'user' ? 'You' : 'AI'}
            </div>
            <div className="bubble-stack">
              <div className={`bubble ${m.role}`}>{m.content}</div>
              {m.booking && <AppointmentConfirmation booking={m.booking} />}
            </div>
          </div>
        ))}

        {sending && (
          <div className="bubble-container assistant">
            <div className="avatar" aria-hidden="true">AI</div>
            <div className="bubble assistant typing">Checking schedule &amp; clinic info…</div>
          </div>
        )}
      </div>

      {suggestedSlots.length > 0 && (
        <div className="suggested-slots-bar">
          <span className="suggested-slots-label">Quick-select a suggested slot:</span>
          <div className="suggested-slots-list">
            {suggestedSlots.map((slot) => (
              <button
                key={`${slot.start_time}-${slot.end_time}`}
                type="button"
                className="slot-pill"
                disabled={sending}
                onClick={() => sendMessage(slot.start_time)}
              >
                {slot.start_time} – {slot.end_time}
              </button>
            ))}
          </div>
        </div>
      )}

      {messages.length > 0 && (
        <div className="chat-actions">
          <div className="quick-actions">
            {QUICK_PROMPTS.slice(0, 4).map((q) => (
              <button
                key={q.label}
                type="button"
                className="chip chip-sm"
                disabled={sending}
                onClick={() => sendMessage(q.text)}
              >
                <span aria-hidden="true">{q.icon}</span>
                <span>{q.label}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      <form
        className="chat-input"
        onSubmit={(e) => {
          e.preventDefault()
          sendMessage()
        }}
      >
        <input
          type="text"
          aria-label="Message the scheduling assistant"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="e.g. 'General consultation on 2024-01-17 afternoon' or 'What insurance do you accept?'"
        />
        <button type="submit" className="btn" disabled={sending || !input.trim()}>
          {sending ? 'Sending…' : 'Send'}
        </button>
      </form>
    </div>
  )
}
