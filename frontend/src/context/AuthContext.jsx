import { createContext, useContext, useEffect, useState } from 'react';
import { api, TOKEN_KEY } from '../lib/api.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState(null);
  const [status, setStatus] = useState(() => (
    localStorage.getItem(TOKEN_KEY) ? 'loading' : 'ready'
  ));

  useEffect(() => {
    const expireSession = () => {
      setToken(null);
      setUser(null);
      setStatus('ready');
    };

    window.addEventListener('ticket-session-expired', expireSession);
    if (!token) {
      setStatus('ready');
      return () => window.removeEventListener('ticket-session-expired', expireSession);
    }

    let active = true;
    setStatus('loading');
    api('/api/auth/me', { token })
      .then((currentUser) => {
        if (active) setUser(currentUser);
      })
      .catch(() => {
        if (active) {
          localStorage.removeItem(TOKEN_KEY);
          setToken(null);
          setUser(null);
        }
      })
      .finally(() => {
        if (active) setStatus('ready');
      });

    return () => {
      active = false;
      window.removeEventListener('ticket-session-expired', expireSession);
    };
  }, [token]);

  async function login(credentials) {
    const result = await api('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
      token: null,
    });
    localStorage.setItem(TOKEN_KEY, result.access_token);
    const currentUser = await api('/api/auth/me', { token: result.access_token });
    setUser(currentUser);
    setToken(result.access_token);
    setStatus('ready');
    return currentUser;
  }

  async function register(details) {
    return api('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(details),
      token: null,
    });
  }

  function logout() {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setStatus('ready');
  }

  return (
    <AuthContext.Provider value={{ token, user, status, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
}