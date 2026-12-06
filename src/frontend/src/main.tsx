import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import VerifyTeacherEmailPage from './pages/VerifyTeacherEmailPage'
import './style.css'

const token = new URLSearchParams(window.location.hash.slice(1)).get('token')
const page = window.location.pathname === '/verify-teacher-email' ? <VerifyTeacherEmailPage token={token} /> : <App />

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>{page}</React.StrictMode>,
)
