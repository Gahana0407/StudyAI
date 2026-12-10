import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Brain, FileText, Layers, Trash2 } from 'lucide-react';
import { extractApiError, materialsApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import LoadingSpinner from '../components/LoadingSpinner';

export default function MaterialDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [material, setMaterial] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    setLoading(true);
    materialsApi
      .get(id)
      .then((res) => setMaterial(res.data.material))
      .catch((err) => setError(extractApiError(err, 'Could not load study material.')))
      .finally(() => setLoading(false));
  }, [id]);

  const handleDelete = async () => {
    if (!window.confirm('Delete this study material permanently?')) return;
    try {
      await materialsApi.remove(id);
      showToast('Material deleted.', 'info');
      navigate('/materials');
    } catch (err) {
      showToast(extractApiError(err, 'Failed to delete material.'), 'error');
    }
  };

  if (loading) return <LoadingSpinner label="Loading material details..." />;
  if (error) return <div className="alert-banner alert-danger">{error}</div>;
  if (!material) return null;

  return (
    <div>
      <div className="page-header">
        <div>
          <Link
            to="/materials"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
              color: 'var(--text-secondary)',
              fontSize: '0.88rem',
              marginBottom: 8,
            }}
          >
            <ArrowLeft size={15} /> Back to My Materials
          </Link>
          <h1 className="page-title">{material.title}</h1>
          <p className="page-subtitle">
            {material.subject} • {material.filename} • {material.word_count} words
          </p>
        </div>

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <Link to={`/summaries?materialId=${material.id}`} className="btn btn-primary btn-sm">
            <FileText size={15} /> Generate Summary
          </Link>
          <Link to={`/flashcards?materialId=${material.id}`} className="btn btn-secondary btn-sm">
            <Layers size={15} /> Flashcards
          </Link>
          <Link to={`/quizzes?materialId=${material.id}`} className="btn btn-secondary btn-sm">
            <Brain size={15} /> Create Quiz
          </Link>
          <button type="button" className="btn btn-danger btn-sm" onClick={handleDelete}>
            <Trash2 size={15} /> Delete
          </button>
        </div>
      </div>

      <div className="card">
        <div className="card-title">
          <FileText size={18} color="#a78bfa" /> Extracted Study Content
        </div>
        <pre
          style={{
            whiteSpace: 'pre-wrap',
            fontFamily: 'inherit',
            fontSize: '0.94rem',
            lineHeight: 1.7,
            color: 'var(--text-primary)',
            maxHeight: 540,
            overflowY: 'auto',
            background: 'var(--bg-secondary)',
            padding: 18,
            borderRadius: 12,
            border: '1px solid var(--border-subtle)',
          }}
        >
          {material.extracted_text}
        </pre>
      </div>
    </div>
  );
}
