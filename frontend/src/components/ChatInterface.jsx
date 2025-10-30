import React, { useRef, useState, useEffect } from 'react'

export default function ChatInterface() {
  const [messages, setMessages] = useState(() => {
    const saved = localStorage.getItem('chat-messages')
    return saved ? JSON.parse(saved) : []
  })
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [convId] = useState(() => {
    const saved = localStorage.getItem('chat-conv-id')
    if (saved) return saved
    const newId = Math.random().toString(36).slice(2)
    localStorage.setItem('chat-conv-id', newId)
    return newId
  })
  const listRef = useRef(null)

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight
    }
  }, [messages])

  useEffect(() => {
    localStorage.setItem('chat-messages', JSON.stringify(messages))
  }, [messages])

  async function send() {
    if (!input.trim() || sending) return
    const userMsg = { role: 'user', content: input }
    setMessages(m => [...m, userMsg])
    setInput('')
    setSending(true)
    try {
      const res = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ conversation_id: convId, message: userMsg.content })
      })
      const data = await res.json()
      const botMsg = { role: 'assistant', content: data.reply }
      setMessages(m => [...m, botMsg])
    } catch (err) {
      setMessages(m => [...m, { role: 'assistant', content: 'Sorry, something went wrong. Please try again.' }])
    } finally {
      setSending(false)
    }
  }

  function onKey(e) {
    if (e.key === 'Enter') send()
  }

  function sendQuickAction(text) {
    setInput(text)
    setTimeout(() => send(), 50)
  }

  function clearChat() {
    setMessages([])
    localStorage.removeItem('chat-messages')
  }

  return (
    <div className="chat">
      <div className="chat-list" ref={listRef}>
        {messages.length === 0 && (
          <div className="chat-empty">
            <div className="chat-empty-text">Hi! I can help schedule your visit or answer clinic FAQs.</div>
            <div className="chat-empty-actions">
              <button className="chip" onClick={() => sendQuickAction('I want to book a visit')}>
                📅 Book visit
              </button>
              <button className="chip" onClick={() => sendQuickAction('What are your clinic hours?')}>
                🕒 Clinic hours
              </button>
              <button className="chip" onClick={() => sendQuickAction('What services do you offer?')}>
                🏥 Services
              </button>
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`bubble-container ${m.role}`}>
            <div className="avatar">
              {m.role === 'user' ? '👤' : '🩺'}
            </div>
            <div className={`bubble ${m.role}`}>{m.content}</div>
          </div>
        ))}
        {sending && (
          <div className="bubble-container assistant">
            <div className="avatar">🩺</div>
            <div className="bubble assistant typing">Typing…</div>
          </div>
        )}
      </div>
      <div className="chat-actions">
        <div className="quick-actions">
          <button className="chip" onClick={() => sendQuickAction('I want to book a visit')}>
            📅 Book visit
          </button>
          <button className="chip" onClick={() => sendQuickAction('What are your clinic hours?')}>
            🕒 Clinic hours
          </button>
          <button className="chip" onClick={() => sendQuickAction('What services do you offer?')}>
            🏥 Services
          </button>
          {messages.length > 0 && (
            <button className="chip clear" onClick={clearChat}>
              🗑️ Clear chat
            </button>
          )}
        </div>
      </div>
      <div className="chat-input">
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={onKey}
          placeholder="Type a message"
        />
        <button className="btn" onClick={send} disabled={sending || !input.trim()}>
          {sending ? 'Sending…' : 'Send'}
        </button>
      </div>
    </div>
  )
}