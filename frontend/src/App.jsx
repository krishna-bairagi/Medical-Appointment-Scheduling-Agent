import React from 'react'
import ChatInterface from './components/ChatInterface.jsx'

export default function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <span className="brand-dot" />
          Medical Appointment Scheduling Agent
        </div>
        <div className="sub">Book visits and get clinic answers.</div>
      </header>
      <main className="app-main">
        <div className="card">
          <ChatInterface />
        </div>
      </main>
    </div>
  )
}