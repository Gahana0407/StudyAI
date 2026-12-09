import React, { useEffect, useState } from 'react';
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip,
} from 'chart.js';
import { Bar, Line } from 'react-chartjs-2';
import { AlertTriangle, BarChart3, CheckCircle2, TrendingUp } from 'lucide-react';
import { analyticsApi, extractApiError } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

export default function AnalyticsPage() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [performance, setPerformance] = useState(null);
  const [weakData, setWeakData] = useState(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [perfRes, weakRes] = await Promise.all([
          analyticsApi.performance(),
          analyticsApi.weakTopics(),
        ]);
        setPerformance(perfRes.data);
        setWeakData(weakRes.data);
      } catch (err) {
        setError(extractApiError(err, 'Failed to load analytics.'));
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  if (loading) return <LoadingSpinner label="Calculating real-time analytics..." />;
  if (error) return <div className="alert-banner alert-danger">{error}</div>;

  const overview = performance?.overview || {};
  const trend = performance?.performance_trend || [];
  const topicAvgs = weakData?.topic_averages || {};
  const weakTopics = weakData?.weak_topics || [];

  const topicLabels = Object.keys(topicAvgs);
  const topicScores = Object.values(topicAvgs);

  const barData = {
    labels: topicLabels.length ? topicLabels : ['No Topics Evaluated'],
    datasets: [
      {
        label: 'Topic Mastery (%)',
        data: topicScores.length ? topicScores : [0],
        backgroundColor: topicScores.map((s) =>
          s >= 70 ? 'rgba(16, 185, 129, 0.7)' : 'rgba(239, 68, 68, 0.7)'
        ),
        borderRadius: 8,
      },
    ],
  };

  const lineData = {
    labels: trend.length ? trend.map((t) => t.label) : ['No Attempts Yet'],
    datasets: [
      {
        label: 'Quiz Score (%)',
        data: trend.length ? trend.map((t) => t.percentage) : [0],
        borderColor: '#3b82f6',
        backgroundColor: 'rgba(59, 130, 246, 0.25)',
        tension: 0.3,
      },
    ],
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      y: { min: 0, max: 100, grid: { color: 'rgba(148,163,184,0.1)' }, ticks: { color: '#94a3b8' } },
      x: { grid: { display: false }, ticks: { color: '#94a3b8' } },
    },
    plugins: { legend: { labels: { color: '#cbd5e1' } } },
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Performance Analytics</h1>
          <p className="page-subtitle">
            Real metrics computed from your uploaded materials, flashcards, quizzes, and study plan.
          </p>
        </div>
      </div>

      <div className="stats-grid">
        <div className="card stat-card">
          <div>
            <div className="stat-label">Learning Progress</div>
            <div className="stat-value">{overview.learning_progress ?? 0}%</div>
          </div>
          <div className="stat-icon">
            <TrendingUp size={20} />
          </div>
        </div>
        <div className="card stat-card">
          <div>
            <div className="stat-label">Average Quiz Score</div>
            <div className="stat-value">{overview.average_quiz_score ?? 0}%</div>
          </div>
          <div className="stat-icon">
            <BarChart3 size={20} />
          </div>
        </div>
        <div className="card stat-card">
          <div>
            <div className="stat-label">Flashcards Known</div>
            <div className="stat-value">
              {overview.flashcards_known ?? 0} / {overview.total_flashcards ?? 0}
            </div>
          </div>
          <div className="stat-icon">
            <CheckCircle2 size={20} />
          </div>
        </div>
        <div className="card stat-card">
          <div>
            <div className="stat-label">Weak Topics Detected</div>
            <div className="stat-value">{weakTopics.length}</div>
          </div>
          <div className="stat-icon" style={{ background: 'rgba(239,68,68,0.18)', color: '#f87171' }}>
            <AlertTriangle size={20} />
          </div>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: 22 }}>
        <div className="card">
          <div className="card-title">Topic-Wise Mastery (%)</div>
          <div style={{ height: 270 }}>
            <Bar data={barData} options={chartOptions} />
          </div>
        </div>

        <div className="card">
          <div className="card-title">Quiz Score Progression</div>
          <div style={{ height: 270 }}>
            <Line data={lineData} options={chartOptions} />
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-title">
          <AlertTriangle size={18} color="#fbbf24" /> Weak Topics Breakdown (&lt; 70% Accuracy)
        </div>
        {weakTopics.length === 0 ? (
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
            No weak topics detected right now. Keep completing quizzes to continuously track topic mastery.
          </p>
        ) : (
          <div className="grid-3">
            {weakTopics.map((wt) => (
              <div
                key={wt.topic}
                style={{
                  padding: '14px 16px',
                  borderRadius: 12,
                  background: 'var(--bg-secondary)',
                  border: '1px solid rgba(239, 68, 68, 0.3)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                  <strong>{wt.topic}</strong>
                  <span className="badge badge-danger">{wt.severity}</span>
                </div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                  Average Score: <strong>{wt.average_score}%</strong> ({wt.attempts} question attempts)
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
