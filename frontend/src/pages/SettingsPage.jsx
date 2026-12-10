import React, { useState } from 'react';
import { RefreshCw, Save, Server, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { authApi, extractApiError } from '../services/api';

export default function SettingsPage() {
  const { user, updateUser, systemStatus, refreshSystemStatus } = useAuth();
  const { showToast } = useToast();

  const [name, setName] = useState(user?.name || '');
  const [dailyHours, setDailyHours] = useState(user?.daily_study_hours || 2);
  const [examDate, setExamDate] = useState(user?.target_exam_date || '');
  const [saving, setSaving] = useState(false);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await authApi.updateProfile({
        name: name.trim(),
        daily_study_hours: Number(dailyHours),
        target_exam_date: examDate,
      });
      updateUser(res.data.user);
      showToast('Profile settings saved!', 'success');
    } catch (err) {
      showToast(extractApiError(err, 'Failed to save settings.'), 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ maxWidth: 860 }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">Settings &amp; System Status</h1>
          <p className="page-subtitle">
            Manage your study preferences and inspect backend AI &amp; database connectivity.
          </p>
        </div>
      </div>

      <div className="grid-2">
        <form className="card" onSubmit={handleSave}>
          <div className="card-title">
            <ShieldCheck size={18} color="#a78bfa" /> Student Profile &amp; Preferences
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="set-name">
              Full Name
            </label>
            <input
              id="set-name"
              className="input"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="set-email">
              Email Address
            </label>
            <input id="set-email" className="input" value={user?.email || ''} disabled />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="set-hours">
              Default Daily Study Hours
            </label>
            <input
              id="set-hours"
              type="number"
              min={0.5}
              max={12}
              step={0.5}
              className="input"
              value={dailyHours}
              onChange={(e) => setDailyHours(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="set-exam">
              Target Exam Date
            </label>
            <input
              id="set-exam"
              type="date"
              className="input"
              value={examDate}
              onChange={(e) => setExamDate(e.target.value)}
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={saving}>
            <Save size={16} /> {saving ? 'Saving...' : 'Save Preferences'}
          </button>
        </form>

        <div className="card">
          <div className="card-title" style={{ justifyContent: 'space-between' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Server size={18} color="#60a5fa" /> Backend Services Status
            </span>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => {
                refreshSystemStatus();
                showToast('System status refreshed.', 'info');
              }}
            >
              <RefreshCw size={13} /> Refresh
            </button>
          </div>

          {!systemStatus ? (
            <div className="alert-banner alert-danger">
              Could not connect to Flask backend at{' '}
              <code>{import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000/api'}</code>.
            </div>
          ) : (
            <div style={{ display: 'grid', gap: 12, fontSize: '0.9rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>API Health</span>
                <span className="badge badge-success">{systemStatus.status.toUpperCase()}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>Groq AI Integration</span>
                <span
                  className={`badge ${
                    systemStatus.ai_configured ? 'badge-success' : 'badge-warning'
                  }`}
                >
                  {systemStatus.ai_configured ? 'Configured' : 'Key Missing'}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>Configured AI Model</span>
                <code>{systemStatus.ai_model}</code>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>Database Mode</span>
                <span className="badge badge-blue">
                  {systemStatus.storage?.mode === 'firebase'
                    ? 'Firebase Firestore'
                    : 'Local JSON Fallback'}
                </span>
              </div>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: 8 }}>
                API keys and Firebase credentials are managed securely on the Flask server via{' '}
                <code>.env</code> and are never exposed to the browser.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
