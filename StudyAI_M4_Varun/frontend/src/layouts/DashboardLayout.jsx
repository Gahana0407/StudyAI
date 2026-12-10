import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  BookOpen,
  Brain,
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  FileText,
  GraduationCap,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  Sparkles,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/materials', label: 'My Materials', icon: BookOpen },
  { to: '/summaries', label: 'AI Summaries', icon: FileText },
  { to: '/flashcards', label: 'Flashcards', icon: Layers },
  { to: '/quizzes', label: 'Quiz Center', icon: Brain },
  { to: '/planner', label: 'Study Planner', icon: CalendarDays },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function DashboardLayout() {
  const { user, logout, systemStatus } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const initials = (user?.name || 'ST')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);

  return (
    <div className="app-shell">
      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div
          onClick={() => setMobileOpen(false)}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.6)',
            zIndex: 35,
          }}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`sidebar ${collapsed ? 'collapsed' : ''} ${
          mobileOpen ? 'mobile-open' : ''
        }`}
      >
        <div className="sidebar-header">
          <div className="brand-mark">
            <div className="brand-icon">
              <GraduationCap size={20} />
            </div>
            <span className="brand-text">StudyAI</span>
          </div>
          <button
            type="button"
            className="btn-icon desktop-collapse-btn"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          </button>
          <button
            type="button"
            className="btn-icon mobile-menu-btn"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation menu"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Main navigation">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
              title={collapsed ? label : undefined}
            >
              <Icon size={19} style={{ flexShrink: 0 }} />
              <span className="nav-label">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <div className="avatar-circle">{initials}</div>
            <div className="sidebar-user-meta">
              <div className="name">{user?.name}</div>
              <div className="email">{user?.email}</div>
            </div>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={handleLogout}
            style={{ width: '100%' }}
            title="Sign out"
          >
            <LogOut size={15} />
            {!collapsed && <span>Log Out</span>}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className={`main-area ${collapsed ? 'sidebar-collapsed' : ''}`}>
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="btn-icon mobile-menu-btn"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu size={20} />
            </button>
            <span style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
              Personalized AI Study Workspace
            </span>
          </div>

          <div className="topbar-right">
            {systemStatus && (
              <>
                <span
                  className={`badge ${
                    systemStatus.ai_configured ? 'badge-success' : 'badge-warning'
                  }`}
                  title={
                    systemStatus.ai_configured
                      ? `Groq AI Active (${systemStatus.ai_model})`
                      : 'Add GROQ_API_KEY in .env to enable AI generation'
                  }
                >
                  <Sparkles size={12} />
                  {systemStatus.ai_configured ? 'Groq AI Ready' : 'AI Key Needed'}
                </span>
                <span className="badge badge-blue">
                  {systemStatus.storage?.mode === 'firebase'
                    ? 'Firebase Cloud'
                    : 'Local JSON Storage'}
                </span>
              </>
            )}
          </div>
        </header>

        <main className="page-content">
          {systemStatus && !systemStatus.ai_configured && (
            <div className="alert-banner alert-warning">
              <Sparkles size={18} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Local Fallback Mode Active:</strong> <code>GROQ_API_KEY</code> is not
                configured yet. Document uploads, rule-based 7-day study scheduling, analytics, and
                storage work normally; add your Groq key in <code>.env</code> to enable AI summaries,
                flashcards, and quiz generation.
              </div>
            </div>
          )}
          <Outlet />
        </main>
      </div>
    </div>
  );
}
