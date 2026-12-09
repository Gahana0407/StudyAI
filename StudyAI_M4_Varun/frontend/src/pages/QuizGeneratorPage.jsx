import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Brain, Clock, Play, Sparkles } from 'lucide-react';
import { extractApiError, materialsApi, quizzesApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import LoadingSpinner from '../components/LoadingSpinner';

export default function QuizGeneratorPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [materials, setMaterials] = useState([]);
  const [history, setHistory] = useState([]);
  const [materialId, setMaterialId] = useState(searchParams.get('materialId') || '');
  const [questionType, setQuestionType] = useState('mcq');
  const [numQuestions, setNumQuestions] = useState(5);
  const [difficulty, setDifficulty] = useState('medium');
  const [topic, setTopic] = useState('');

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [matRes, histRes] = await Promise.all([
          materialsApi.list(),
          quizzesApi.history(),
        ]);
        const matList = matRes.data.materials || [];
        setMaterials(matList);
        setHistory(histRes.data.history || []);
        if (!materialId && matList.length > 0) {
          setMaterialId(matList[0].id);
        }
      } catch (err) {
        setError(extractApiError(err, 'Failed to load quiz center.'));
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!materialId) {
      setError('Please select a study material first.');
      return;
    }
    setError('');
    setGenerating(true);
    try {
      const res = await quizzesApi.generate({
        material_id: materialId,
        question_type: questionType,
        num_questions: Number(numQuestions),
        difficulty,
        topic: topic.trim(),
      });
      const quiz = res.data.quiz;
      showToast('Quiz generated! Good luck!', 'success');
      navigate(`/quizzes/${quiz.id}/attempt`, { state: { quiz } });
    } catch (err) {
      const msg = extractApiError(err, 'Failed to generate quiz.');
      setError(msg);
      showToast(msg, 'error');
    } finally {
      setGenerating(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading Quiz Center..." />;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Quiz Center</h1>
          <p className="page-subtitle">
            Generate MCQ, True/False, or Short-Answer assessments evaluated securely on the server.
          </p>
        </div>
      </div>

      <div className="grid-2">
        {/* Quiz Generator Form */}
        <form className="card" onSubmit={handleGenerate}>
          <div className="card-title">
            <Brain size={18} color="#a78bfa" /> Configure New Quiz
          </div>

          {error && <div className="alert-banner alert-danger">{error}</div>}

          <div className="form-group">
            <label className="form-label" htmlFor="qz-material">
              Study Material
            </label>
            <select
              id="qz-material"
              className="select"
              value={materialId}
              onChange={(e) => setMaterialId(e.target.value)}
            >
              <option value="">-- Choose a study material --</option>
              {materials.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.title} ({m.subject})
                </option>
              ))}
            </select>
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label className="form-label" htmlFor="qz-type">
                Question Type
              </label>
              <select
                id="qz-type"
                className="select"
                value={questionType}
                onChange={(e) => setQuestionType(e.target.value)}
              >
                <option value="mcq">Multiple Choice (MCQ)</option>
                <option value="true_false">True or False</option>
                <option value="short_answer">Short Answer</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="qz-diff">
                Difficulty Level
              </label>
              <select
                id="qz-diff"
                className="select"
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
              >
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label className="form-label" htmlFor="qz-count">
                Number of Questions
              </label>
              <input
                id="qz-count"
                type="number"
                min={1}
                max={15}
                className="input"
                value={numQuestions}
                onChange={(e) => setNumQuestions(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="qz-topic">
                Specific Topic (Optional)
              </label>
              <input
                id="qz-topic"
                className="input"
                placeholder="e.g. Deadlock Prevention"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
              />
            </div>
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            style={{ width: '100%' }}
            disabled={generating || !materialId}
          >
            {generating ? (
              <>
                <span className="spinner" style={{ width: 16, height: 16 }} /> Generating Quiz...
              </>
            ) : (
              <>
                <Sparkles size={16} /> Generate &amp; Start Quiz
              </>
            )}
          </button>
        </form>

        {/* Past Quiz Attempts */}
        <div className="card">
          <div className="card-title">
            <Clock size={18} color="#60a5fa" /> Quiz History ({history.length})
          </div>
          {history.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              You haven&apos;t completed any quizzes yet. Generate your first quiz on the left to
              test your understanding and identify weak topics.
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxHeight: 380, overflowY: 'auto' }}>
              {history.map((item) => (
                <div
                  key={item.id}
                  style={{
                    padding: '12px 14px',
                    borderRadius: 12,
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-subtle)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    gap: 10,
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, fontSize: '0.92rem' }}>{item.topic}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                      {item.material_title} • {item.question_type.toUpperCase()} • {item.difficulty}
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <span
                      className={`badge ${
                        item.percentage >= 70 ? 'badge-success' : 'badge-warning'
                      }`}
                    >
                      {item.percentage}%
                    </span>
                    <Link to={`/quizzes/${item.quiz_id}/results`} className="btn btn-secondary btn-sm">
                      <Play size={13} /> Results
                    </Link>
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
