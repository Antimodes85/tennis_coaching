import { useState } from 'react';

const API_URL = 'http://127.0.0.1:8000';

function App() {
  const [mode, setMode] = useState('signup');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [verificationToken, setVerificationToken] = useState('');
  const [sessionType, setSessionType] = useState('Lesson');
  const [preferredTime, setPreferredTime] = useState('');
  const [notes, setNotes] = useState('');

  const handleAuth = async (e) => {
    e.preventDefault();
    const endpoint = mode === 'signup' ? '/auth/signup' : '/auth/login';
    const response = await fetch(`${API_URL}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    const data = await response.json();
    setMessage(data.message || data.detail || 'Request completed');
    if (data.verification_token) {
      setVerificationToken(data.verification_token);
    }
  };

  const handleVerify = async (e) => {
    e.preventDefault();
    const response = await fetch(`${API_URL}/auth/verify`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token: verificationToken }),
    });
    const data = await response.json();
    setMessage(data.message || data.detail || 'Verified');
  };

  const handleBooking = async (e) => {
    e.preventDefault();
    const response = await fetch(`${API_URL}/bookings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_type: sessionType, preferred_time: preferredTime, notes }),
    });
    const data = await response.json();
    setMessage(data.message || data.detail || 'Booking submitted');
  };

  return (
    <div className="page">
      <header>
        <h1>Antimodez Coaching</h1>
        <p>Private tennis coaching for juniors and adults, from recreational to performance level.</p>
      </header>

      <section className="card">
        <h2>Account</h2>
        <div className="tabs">
          <button onClick={() => setMode('signup')} className={mode === 'signup' ? 'active' : ''}>Sign up</button>
          <button onClick={() => setMode('login')} className={mode === 'login' ? 'active' : ''}>Log in</button>
        </div>
        <form onSubmit={handleAuth}>
          <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" />
          <input value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" type="password" />
          <button type="submit">{mode === 'signup' ? 'Create account' : 'Log in'}</button>
        </form>
        <form onSubmit={handleVerify} className="verify-form">
          <input value={verificationToken} onChange={(e) => setVerificationToken(e.target.value)} placeholder="Verification token" />
          <button type="submit">Verify email</button>
        </form>
      </section>

      <section className="card">
        <h2>Book a session</h2>
        <form onSubmit={handleBooking}>
          <label>
            Session type
            <select value={sessionType} onChange={(e) => setSessionType(e.target.value)}>
              <option>Lesson</option>
              <option>Hitting Session</option>
              <option>Strategy Session</option>
            </select>
          </label>
          <input value={preferredTime} onChange={(e) => setPreferredTime(e.target.value)} placeholder="Preferred time" />
          <textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Notes for coach" />
          <button type="submit">Book now</button>
        </form>
      </section>

      {message && <p className="message">{message}</p>}
    </div>
  );
}

export default App;
