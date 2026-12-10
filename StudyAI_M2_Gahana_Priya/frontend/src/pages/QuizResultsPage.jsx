import React, { useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowLeft,
  Award,
  CalendarDays,
  CheckCircle2,
  XCircle,
} from 'lucide-react';
import { extractApiError, quizzesApi } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

export default function QuizResultsPage() {
  const { quizId } = useParams();
  const location = useLocation();
  const [result, setResult] = useState(location.state?.result || null);
  const [loading, setLoading] = useState(!location.state?.result);
  const [error, setError] = useState('');

  useEffect(() => {
    if (result) return;
    setLoading(true);
    quizzesApi
      .results(quizId)
      .then((res) => setResult(res.data.result))
      .catch((err) => setError(extractApiError(err, 'Could not load quiz results.')))
      .finally(() => setLoading(false));
  }, [quizId]);

  if (loading) return <LoadingSpinner label="Loading quiz evaluation..." />;
  if (error) return <div className="alert-banner alert-danger">{error}</div>;
  if (!result) return null;

  const passed = result.percentage >= 70;

  return (
    <div style={{ maxWidth: 920, margin: '0 auto' }}>
      <div className="page-header">
        <div>
          <Link
            to="/quizzes"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
              color: 'var(--text-secondary)',
              fontSize: '0.88rem',
              marginBottom: 8,
            }}
          >
            <ArrowLeft size={15} /> Back to Quiz Center
          </Link>
          <h1 className="page-title">Quiz Evaluation Results</h1>
          <p className="page-subtitle">
            {result.material_title} • {result.topic} ({result.difficulty})
          </p>
        </div>

        <Link to="/planner" className="btn btn-primary">
          <CalendarDays size={16} /> Update Study Plan
        </Link>
      </div>

      {/* Summary Score Card */}
      <div className="card-glass" style={{ marginBottom: 22 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 18 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <div
              className="stat-icon"
              style={{
                width: 58,
                height: 58,
                borderRadius: 16,
                background: passed ? 'rgba(16,185,129,0.2)' : 'rgba(245,158,11,0.2)',
                color: passed ? '#34d399' : '#fbbf24',
              }}
            >
              <Award size={30} />
            </div>
            <div>
              <div style={{ fontSize: '2rem', fontWeight: 800 }}>
                {result.percentage}%{' '}
                <span style={{ fontSize: '1rem', color: 'var(--text-secondary)', fontWeight: 500 }}>
                  ({result.score} / {result.max_score})
                </span>
              </div>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.94rem' }}>{result.feedback}</p>
            </div>
          </div>
          <span className={`badge ${passed ? 'badge-success' : 'badge-warning'}`}>
            {passed ? 'Strong Performance' : 'Needs Review'}
          </span>
        </div>

        {result.weak_topics && result.weak_topics.length > 0 && (
          <div style={{ marginTop: 16, paddingTop: 14, borderTop: '1px solid var(--border-subtle)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8, fontSize: '0.88rem', color: '#fde68a' }}>
              <AlertTriangle size={16} /> Weak Topics Flagged for Revision:
            </div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {result.weak_topics.map((wt) => (
                <span key={wt} className="badge badge-danger">
                  {wt}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Question Breakdown */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        {(result.evaluated_questions || []).map((q, idx) => (
          <div
            key={q.id || idx}
            className="card"
            style={{
              borderLeft: `4px solid ${q.is_correct ? 'var(--success)' : 'var(--danger)'}`,
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, marginBottom: 8 }}>
              <span className="badge badge-purple">
                Q{idx + 1} • {q.topic}
              </span>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                {q.uncertain && (
                  <span className="badge badge-warning">Partial / Uncertain</span>
                )}
                {q.is_correct ? (
                  <span className="badge badge-success">
                    <CheckCircle2 size={13} /> Correct ({q.score})
                  </span>
                ) : (
                  <span className="badge badge-danger">
                    <XCircle size={13} /> Incorrect ({q.score})
                  </span>
                )}
              </div>
            </div>

            <h3 style={{ fontSize: '1.02rem', fontWeight: 600, marginBottom: 10 }}>
              {q.question}
            </h3>

            <div style={{ display: 'grid', gap: 6, fontSize: '0.9rem' }}>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Your Answer: </span>
                <span style={{ color: q.is_correct ? '#6ee7b7' : '#fca5a5', fontWeight: 500 }}>
                  {q.user_answer || '(No answer submitted)'}
                </span>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Correct / Reference Answer: </span>
                <span style={{ color: '#93c5fd', fontWeight: 500 }}>{q.correct_answer}</span>
              </div>
              {q.feedback && (
                <div style={{ color: 'var(--text-secondary)' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Feedback: </span>
                  {q.feedback}
                </div>
              )}
              {q.explanation && (
                <div
                  style={{
                    marginTop: 6,
                    padding: '10px 12px',
                    borderRadius: 10,
                    background: 'var(--bg-secondary)',
                    color: 'var(--text-secondary)',
                  }}
                >
                  <strong style={{ color: 'var(--text-primary)' }}>Explanation: </strong>
                  {q.explanation}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
