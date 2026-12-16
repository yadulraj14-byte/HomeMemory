
import { useState } from 'react';
import api from './api';
import './Login.css';

function Login({ onLogin , onShowRegister}) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (event) => {
    event.preventDefault();
    setError('');
    setLoading(true);

    try {
      const response = await api.post('login/', {
        username,
        password,
      });

      const { access, refresh } = response.data;

      if (!access || !refresh) {
        throw new Error('The server did not return both tokens.');
      }

      localStorage.setItem('access_token', access);
      localStorage.setItem('refresh_token', refresh);

      setUsername('');
      setPassword('');
      onLogin();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.response?.data?.message ||
        'Login failed. Check your username and password.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-logo">H</div>

        <h1>Welcome home</h1>
        <p className="login-subtitle">
          Your family's home, thoughtfully managed.
        </p>

        <form onSubmit={handleLogin}>
          <label htmlFor="username">Username</label>
          <input
            id="username"
            name="username"
            type="text"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            placeholder="Enter your username"
            autoComplete="username"
            required
          />

          <label htmlFor="password">Password</label>
          <input
            id="password"
            name="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="Enter your password"
            autoComplete="current-password"
            required
          />

          {error && <p className="login-error">{error}</p>}

          <button type="submit" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign in to HomeMemory'}
          </button>
        </form>

        

        <p className="login-footer">
          A smarter, more organized home starts here.
        </p>

        <p className="login-footer">
  New to HomeMemory?{' '}
  <button
    type="button"
    className="login-register-link"
    onClick={onShowRegister}
  >
    Create an account
  </button>
</p>
      </div>
    </div>
  );
}

export default Login;