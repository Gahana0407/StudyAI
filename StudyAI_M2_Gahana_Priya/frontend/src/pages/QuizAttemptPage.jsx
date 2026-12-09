import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { CheckCircle, ChevronLeft, ChevronRight, Send } from 'lucide-react';
import { extractApiError, quizzesApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import LoadingSpinner from '../components/LoadingSpinner';

export default function QuizAttemptPage() {
  const { quizId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [quiz, setQuiz] = useState(location.state?.quiz || null);
  const [loading, setLoading] = useState(!location.state?.quiz);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (quiz) return;
    setLoading(true);
    quizzesApi
      .get(quizId)
      .then((res) => {
        const fetched = res.data.quiz;
        if (fetched.submitted) {
          navigate(`/quizzes/${quizId}/results`, { replace: true });
          return;
        }
        setQuiz(fetched);
      })
      .catch((err) => setError(extractApiError(err, 'Failed to load quiz.')))
      .finally(() => setLoading(false));
  }, [quizId]);

  if (loading) return <LoadingSpinner label="Loading quiz questions..." />;
  if (error) return <div className="alert-banner alert-danger">{error}</div>;
  if (!quiz) return null;

  const questions = quiz.questions || [];
  const currentQ = questions[currentIdx];
  const answeredCount = Object.keys(answers).filter((k) => String(answers[k] || '').trim()).length;
  const progressPct = questions.length ? Math.round(((currentIdx + 1) / questions.length) * 100) : 0;

  const setAnswer = (qid, value) => {
    setAnswers((prev) => ({ ...prev, [qid]: value }));
  };

  const handleSubmit = async () => {
    setSubmitting(true);
    setError('');
    try {
      const res = await quizzesApi.submit(quizId, answers);
      showToast('Quiz submitted and evaluated!', 'success');
      navigate(`/quizzes/${quizId}/results`, {
        state: { result: res.data.result },
        replace: true,
      });
    } catch (err) {
      const msg = extractApiError(err, 'Failed to submit quiz.');
      setError(msg);
      showToast(msg, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ maxWidth: 820, margin: '0 auto' }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">{quiz.topic} Quiz</h1>
          <p className="page-subtitle">
            {quiz.material_title} • {quiz.difficulty} • {questions.length} Questions
          </p>
        </div>
        <span className="badge badge-purple">
          Answered {answeredCount} / {questions.length}
        </span>
      </div>

      {/* Progress */}
      <div style={{ marginBottom: 20 }}>
        <div className="progress-track">
          <div className="progress-fill" style={{ width: `${progressPct}%` }} />
        </div>
      </div>

      {currentQ && (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 14 }}>
            <span className="badge badge-blue">
              Question {currentIdx + 1} of {questions.length}
            </span>
            <span className="badge badge-purple">{currentQ.topic}</span>
          </div>

          <h2 style={{ fontSize: '1.2rem', fontWeight: 600, marginBottom: 20 }}>
            {currentQ.question}
          </h2>

          {currentQ.type === 'short_answer' ? (
            <div className="form-group">
              <label className="form-label" htmlFor={`ans-${currentQ.id}`}>
                Your Answer
              </label>
              <textarea
                id={`ans-${currentQ.id}`}
                className="textarea"
                rows={4}
                placeholder="Write a clear, concise answer based on your study material..."
                value={answers[currentQ.id] || ''}
                onChange={(e) => setAnswer(currentQ.id, e.target.value)}
              />
            </div>
          ) : (
            <div>
              {(currentQ.options || []).map((option, idx) => {
                const isSelected = answers[currentQ.id] === option;
                return (
                  <button
                    key={idx}
                    type="button"
                    className={`quiz-option ${isSelected ? 'selected' : ''}`}
                    onClick={() => setAnswer(currentQ.id, option)}
                  >
                    <CheckCircle
                      size={18}
                      color={isSelected ? '#a78bfa' : '#64748b'}
                      style={{ flexShrink: 0 }}
                    />
                    <span>{option}</span>
                  </button>
                );
              })}
            </div>
          )}

          {/* Navigation */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              marginTop: 22,
              paddingTop: 16,
              borderTop: '1px solid var(--border-subtle)',
            }}
          >
            <button
              type="button"
              className="btn btn-secondary"
              disabled={currentIdx === 0}
              onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
            >
              <ChevronLeft size={16} /> Previous
            </button>

            <div style={{ display: 'flex', gap: 10 }}>
              {currentIdx < questions.length - 1 ? (
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => setCurrentIdx((i) => Math.min(questions.length - 1, i + 1))}
                >
                  Next <ChevronRight size={16} />
                </button>
              ) : (
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleSubmit}
                  disabled={submitting}
                >
                  {submitting ? (
                    <>
                      <span className="spinner" style={{ width: 16, height: 16 }} /> Evaluating...
                    </>
                  ) : (
                    <>
                      <Send size={16} /> Submit Quiz
                    </>
                  )}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
