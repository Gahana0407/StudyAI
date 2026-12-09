import React, { createContext, useContext, useEffect, useState } from 'react';
import { authApi, healthApi } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem('studyai_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('studyai_token') || '');
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('studyai_token')));
  const [systemStatus, setSystemStatus] = useState(null);

  const refreshSystemStatus = async () => {
    try {
      const res = await healthApi.check();
      setSystemStatus(res.data);
    } catch {
      setSystemStatus(null);
    }
  };

  useEffect(() => {
    refreshSystemStatus();
    if (!token) {
      setLoading(false);
      return;
    }
    authApi
      .me()
      .then((res) => {
        setUser(res.data.user);
        localStorage.setItem('studyai_user', JSON.stringify(res.data.user));
      })
      .catch(() => {
        localStorage.removeItem('studyai_token');
        localStorage.removeItem('studyai_user');
        setToken('');
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const saveSession = (nextUser, nextToken) => {
    localStorage.setItem('studyai_token', nextToken);
    localStorage.setItem('studyai_user', JSON.stringify(nextUser));
    setToken(nextToken);
    setUser(nextUser);
  };

  const login = async (email, password) => {
    const res = await authApi.login({ email, password });
    saveSession(res.data.user, res.data.token);
    return res.data.user;
  };

  const register = async (name, email, password) => {
    const res = await authApi.register({ name, email, password });
    saveSession(res.data.user, res.data.token);
    return res.data.user;
  };

  const logout = async () => {
    try {
      if (token) await authApi.logout();
    } catch {
      // Ignore network error during logout cleanup
    } finally {
      localStorage.removeItem('studyai_token');
      localStorage.removeItem('studyai_user');
      setToken('');
      setUser(null);
    }
  };

  const updateUser = (nextUser) => {
    setUser(nextUser);
    localStorage.setItem('studyai_user', JSON.stringify(nextUser));
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        systemStatus,
        refreshSystemStatus,
        login,
        register,
        logout,
        updateUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
