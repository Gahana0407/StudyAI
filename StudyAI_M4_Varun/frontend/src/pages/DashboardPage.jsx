import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Brain,
  CalendarDays,
  CheckSquare,
  FileText,
  Layers,
  TrendingUp,
  Upload,
} from 'lucide-react';
import {
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Title,
  Tooltip,
  ArcElement,
} from 'chart.js';
import { Doughnut, Line } from 'react-chartjs-2';
import { useAuth } from '../context/AuthContext';
import { analyticsApi, extractApiError, scheduleApi } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

export default function DashboardPage() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [overviewData, setOverviewData] = useState(null);
  const [perfData, setPerfData] = useState(null);
  const [schedule, setSchedule] = useState(null);

  useEffect(() => {
    let active = true;
    async function loadDashboard() {
      setLoading(true);
      try {
        const [ovRes, perfRes, schRes] = await Promise.all([
          analyticsApi.overview(),
          analyticsApi.performance(),
          scheduleApi.get(),
        ]);
        if (!active) return;
        setOverviewData(ovRes.data);
        setPerfData(perfRes.data);
        setSchedule(schRes.data.schedule);
      } catch (err) {
        if (active) setError(extractApiError(err, 'Failed to load dashboard data.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    loadDashboard();
    return () => {
      active = false;
    };
  }, []);

  if (loading) return <LoadingSpinner label="Loading your personalized dashboard..." />;

  const stats = overviewData?.overview || {};
  const recentMaterials = overviewData?.recent_materials || [];
  const recentQuizzes = overviewData?.recent_quizzes || [];
  const weakTopics = overviewData?.weak_topics || [];
  const trend = perfData?.performance_trend || [];
  const upcomingTasks = (schedule?.days || []).filter((d) => !d.completed).slice(0, 3);

  const lineData = {
    labels: trend.length ? trend.map((t) => t.label) : ['No quizzes yet'],
    datasets: [
      {
        label: 'Quiz Score (%)',
        data: trend.length ? trend.map((t) => t.percentage) : [0],
        borderColor: '#7c3aed',
        backgroundColor: 'rgba(124, 58, 237, 0.18)',
        tension: 0.35,
        fill: true,
        pointBackgroundColor: '#3b82f6',
      },
    ],
  };

  const progressPct = stats.learning_progress || 0;
  const doughnutData = {
    labels: ['Progress Achieved', 'Remaining'],
    datasets: [
      {
        data: [progressPct, Math.max(0, 100 - progressPct)],
        backgroundColor: ['#7c3aed', 'rgba(148, 163, 184, 0.15)'],
        borderWidth: 0,
      },
    ],
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Welcome back, {user?.name || 'Student'}</h1>
          <p className="page-subtitle">
            Track your study materials, AI-generated resources, quiz mastery, and adaptive plan.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <Link to="/materials" className="btn btn-primary">
            <Upload size={16} /> Upload Material
          </Link>
          <Link to="/quizzes" className="btn btn-secondary">
            <Brain size={16} /> Take a Quiz
          </Link>
          <Link to="/planner" className="btn btn-secondary">
            <CalendarDays size={16} /> Study Planner
          </Link>
        </div>
      </div>

      {error && <div className="alert-banner alert-danger">{error}</div>}

      {/* Top Stats */}
      <div className="stats-grid">
        <div className="card stat-card">
          <div>
            <div className="stat-label">Total Study Materials</div>
            <div className="stat-value">{stats.total_materials ?? 0}</div>
          </div>
          <div className="stat-icon">
            <BookOpen size={20} />
          </div>
        </div>
        <div className="card stat-card">
          <div>
            <div className="stat-label">AI Summaries</div>
            <div className="stat-value">{stats.total_summaries ?? 0}</div>
          </div>
          <div className="stat-icon" style={{ background: 'rgba(59, 130, 246, 0.18)', color: '#60a5fa' }}>
            <FileText size={20} />
          </div>
        </div>
        <div className="card stat-card">
          <div>
            <div className="stat-label">Quizzes Completed</div>
            <div className="stat-value">{stats.total_quizzes ?? 0}</div>
          </div>
          <div className="stat-icon" style={{ background: 'rgba(16, 185, 129, 0.18)', color: '#34d399' }}>
            <Brain size={20} />
          </div>
        </div>
        <div className="card stat-card">
          <div>
            <div className="stat-label">Average Score</div>
            <div className="stat-value">{stats.average_quiz_score ?? 0}%</div>
          </div>
          <div className="stat-icon" style={{ background: 'rgba(245, 158, 11, 0.18)', color: '#fbbf24' }}>
            <TrendingUp size={20} />
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid-2" style={{ marginBottom: 22 }}>
        <div className="card">
          <div className="card-title">
            <TrendingUp size={18} color="#a78bfa" /> Quiz Performance Trend
          </div>
          <div style={{ height: 240 }}>
            <Line
              data={lineData}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                  y: { min: 0, max: 100, grid: { color: 'rgba(148,163,184,0.1)' }, ticks: { color: '#94a3b8' } },
                  x: { grid: { display: false }, ticks: { color: '#94a3b8' } },
                },
                plugins: { legend: { labels: { color: '#cbd5e1' } } },
              }}
            />
          </div>
        </div>

        <div className="card">
          <div className="card-title">
            <Layers size={18} color="#60a5fa" /> Overall Learning Progress ({progressPct}%)
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 24, flexWrap: 'wrap' }}>
            <div style={{ width: 190, height: 190, margin: '0 auto' }}>
              <Doughnut
                data={doughnutData}
                options={{
                  cutout: '72%',
                  plugins: { legend: { display: false } },
                }}
              />
            </div>
            <div style={{ flex: 1, minWidth: 180, display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                  Flashcards Mastered
                </div>
                <div style={{ fontWeight: 700 }}>
                  {stats.flashcards_known ?? 0} / {stats.total_flashcards ?? 0}
                </div>
              </div>
              <div>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                  Study Plan Completion
                </div>
                <div style={{ fontWeight: 700 }}>
                  {stats.schedule_completed_days ?? 0} / {stats.schedule_total_days ?? 0} days (
                  {stats.schedule_completion_pct ?? 0}%)
                </div>
              </div>
              <Link to="/analytics" className="btn btn-secondary btn-sm" style={{ alignSelf: 'flex-start' }}>
                Full Analytics <ArrowRight size={14} />
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Details Row */}
      <div className="grid-3">
        {/* Recent Materials */}
        <div className="card">
          <div className="card-title">
            <BookOpen size={18} color="#a78bfa" /> Recent Study Materials
          </div>
          {recentMaterials.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.88rem' }}>
              No materials uploaded yet.{' '}
              <Link to="/materials" style={{ color: '#93c5fd', textDecoration: 'underline' }}>
                Upload your first note
              </Link>
              .
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {recentMaterials.map((m) => (
                <Link
                  key={m.id}
                  to={`/materials/${m.id}`}
                  style={{
                    padding: '10px 12px',
                    borderRadius: 10,
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-subtle)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>{m.title}</div>
                    <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                      {m.subject} • {m.word_count} words
                    </div>
                  </div>
                  <span className="badge badge-purple">{m.file_type.toUpperCase()}</span>
                </Link>
              ))}
            </div>
          )}
        </div>

        {/* Weak Topics & Recent Quizzes */}
        <div className="card">
          <div className="card-title">
            <AlertTriangle size={18} color="#fbbf24" /> Weak Topics &amp; Recent Quizzes
          </div>
          {weakTopics.length > 0 && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 14 }}>
              {weakTopics.map((w) => (
                <span key={w.topic} className="badge badge-danger">
                  {w.topic} ({w.average_score}%)
                </span>
              ))}
            </div>
          )}
          {recentQuizzes.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.88rem' }}>
              No quizzes attempted yet. Take a quiz to detect weak topics automatically.
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {recentQuizzes.map((q) => (
                <Link
                  key={q.quiz_id}
                  to={`/quizzes/${q.quiz_id}/results`}
                  style={{
                    padding: '10px 12px',
                    borderRadius: 10,
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-subtle)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>{q.topic}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                      {q.score} / {q.max_score} points
                    </div>
                  </div>
                  <span
                    className={`badge ${
                      q.percentage >= 70 ? 'badge-success' : 'badge-warning'
                    }`}
                  >
                    {q.percentage}%
                  </span>
                </Link>
              ))}
            </div>
          )}
        </div>

        {/* Upcoming Study Tasks */}
        <div className="card">
          <div className="card-title">
            <CheckSquare size={18} color="#34d399" /> Upcoming Study Tasks
          </div>
          {upcomingTasks.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.88rem' }}>
              No pending study tasks.{' '}
              <Link to="/planner" style={{ color: '#93c5fd', textDecoration: 'underline' }}>
                Generate a 7-day study schedule
              </Link>
              .
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {upcomingTasks.map((task) => (
                <div
                  key={task.id}
                  style={{
                    padding: '10px 12px',
                    borderRadius: 10,
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-subtle)',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                    <strong style={{ fontSize: '0.88rem' }}>{task.day_label}: {task.topic}</strong>
                    <span className={`badge ${task.priority === 'High' ? 'badge-danger' : 'badge-blue'}`}>
                      {task.priority}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                    {task.learning_activity}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
