
import { useState } from 'react';
import api from './api';
import './register.css';

function Register({ onRegistered, onShowLogin }) {
  const [formData, setFormData] = useState({
    username: '',
    first_name: '',
    last_name: '',
    email: '',
    password: '',
    family_role: 'son',
  });

  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      await api.post('register/', formData);

      setSuccess('Account created successfully! You can now log in.');

      setFormData({
        username: '',
        first_name: '',
        last_name: '',
        email: '',
        password: '',
        family_role: 'son',
      });

      if (onRegistered) {
        onRegistered();
      }
    } catch (err) {
      const data = err.response?.data;

      if (data && typeof data === 'object') {
        const messages = Object.entries(data)
          .map(([field, value]) => {
            const details = Array.isArray(value)
              ? value.join(' ')
              : typeof value === 'string'
                ? value
                : JSON.stringify(value);

            return `${field}: ${details}`;
          });

        setError(messages.join(' | ') || 'Registration failed.');
      } else {
        setError('Could not connect to HomeMemory. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="register-page">
      <div className="register-card">
        <div className="register-logo">H</div>

        <h1>Create your account</h1>
        <p className="register-subtitle">
          Start managing your family's home in one place.
        </p>

        <form onSubmit={handleSubmit}>
          <div className="register-name-row">
            <div className="register-field">
              <label htmlFor="first_name">First name</label>
              <input
                id="first_name"
                name="first_name"
                value={formData.first_name}
                onChange={handleChange}
                placeholder="First name"
                autoComplete="given-name"
              />
            </div>

            <div className="register-field">
              <label htmlFor="last_name">Last name</label>
              <input
                id="last_name"
                name="last_name"
                value={formData.last_name}
                onChange={handleChange}
                placeholder="Last name"
                autoComplete="family-name"
              />
            </div>
          </div>

          <div className="register-field">
            <label htmlFor="reg_username">Username</label>
            <input
              id="reg_username"
              name="username"
              value={formData.username}
              onChange={handleChange}
              placeholder="Choose a username"
              autoComplete="username"
              required
            />
          </div>

          <div className="register-field">
            <label htmlFor="reg_email">Email address</label>
            <input
              id="reg_email"
              name="email"
              type="email"
              value={formData.email}
              onChange={handleChange}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />
          </div>

          <div className="register-field">
            <label htmlFor="reg_password">Password</label>
            <input
              id="reg_password"
              name="password"
              type="password"
              value={formData.password}
              onChange={handleChange}
              placeholder="Create a password"
              autoComplete="new-password"
              required
            />
          </div>

          <div className="register-field">
            <label htmlFor="family_role">Family role</label>
            <select
              id="family_role"
              name="family_role"
              value={formData.family_role}
              onChange={handleChange}
              required
            >
              <option value="father">Father</option>
              <option value="mother">Mother</option>
              <option value="son">Son</option>
              <option value="daughter">Daughter</option>
            </select>
          </div>

          {error && <p className="register-error">{error}</p>}
          {success && <p className="register-success">{success}</p>}

          <button type="submit" disabled={loading}>
            {loading ? 'Creating account...' : 'Create account'}
          </button>
        </form>

        <p className="register-footer">
          Already have an account?{' '}
          <button
            type="button"
            className="register-link"
            onClick={onShowLogin}
          >
            Log in
          </button>
        </p>
      </div>
    </div>
  );
}

export default Register;
