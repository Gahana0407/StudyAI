import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Eye,
  Layers,
  RotateCcw,
  Shuffle,
  Sparkles,
} from 'lucide-react';
import { extractApiError, flashcardsApi, materialsApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import LoadingSpinner from '../components/LoadingSpinner';
import EmptyState from '../components/EmptyState';

export default function FlashcardsPage() {
  const [searchParams] = useSearchParams();
  const { showToast } = useToast();

  const [materials, setMaterials] = useState([]);
  const [cards, setCards] = useState([]);
  const [selectedMaterialId, setSelectedMaterialId] = useState(
    searchParams.get('materialId') || ''
  );
  const [count, setCount] = useState(8);
  const [topic, setTopic] = useState('');
  const [filterMaterial, setFilterMaterial] = useState('');

  const [currentIdx, setCurrentIdx] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  const loadData = async () => {
    setLoading(true);
    try {
      const [matRes, fcRes] = await Promise.all([
        materialsApi.list(),
        flashcardsApi.list(),
      ]);
      const matList = matRes.data.materials || [];
      setMaterials(matList);
      setCards(fcRes.data.flashcards || []);
      if (!selectedMaterialId && matList.length > 0) {
        setSelectedMaterialId(matList[0].id);
      }
    } catch (err) {
      setError(extractApiError(err, 'Failed to load flashcards.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const visibleCards = filterMaterial
    ? cards.filter((c) => c.material_id === filterMaterial)
    : cards;

  const currentCard = visibleCards[currentIdx] || null;

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!selectedMaterialId) {
      setError('Select a study material first.');
      return;
    }
    setError('');
    setGenerating(true);
    try {
      const res = await flashcardsApi.generate({
        material_id: selectedMaterialId,
        count: Number(count),
        topic: topic.trim(),
      });
      const created = res.data.flashcards || [];
      setCards((prev) => [...created, ...prev]);
      setCurrentIdx(0);
      setFlipped(false);
      showToast(`Generated ${created.length} interactive flashcards!`, 'success');
    } catch (err) {
      const msg = extractApiError(err, 'Failed to generate flashcards.');
      setError(msg);
      showToast(msg, 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleShuffle = () => {
    if (visibleCards.length < 2) return;
    const shuffled = [...cards].sort(() => Math.random() - 0.5);
    setCards(shuffled);
    setCurrentIdx(0);
    setFlipped(false);
    showToast('Flashcards shuffled!', 'info');
  };

  const handleMarkStatus = async (status) => {
    if (!currentCard) return;
    try {
      const res = await flashcardsApi.updateStatus(currentCard.id, status);
      const updated = res.data.flashcard;
      setCards((prev) => prev.map((c) => (c.id === updated.id ? updated : c)));
      showToast(
        status === 'known' ? 'Marked as Known!' : 'Marked for Revision!',
        status === 'known' ? 'success' : 'info'
      );
      if (currentIdx < visibleCards.length - 1) {
        setCurrentIdx((i) => i + 1);
        setFlipped(false);
      }
    } catch (err) {
      showToast(extractApiError(err, 'Failed to update flashcard status.'), 'error');
    }
  };

  const knownCount = visibleCards.filter((c) => c.status === 'known').length;
  const revCount = visibleCards.filter((c) => c.status === 'needs_revision').length;
  const masteryPct = visibleCards.length
    ? Math.round((knownCount / visibleCards.length) * 100)
    : 0;

  if (loading) return <LoadingSpinner label="Loading flashcards..." />;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Interactive Flashcards</h1>
          <p className="page-subtitle">
            Practice active recall with AI-generated Q&amp;A cards and track your mastery.
          </p>
        </div>
      </div>

      {/* Generator Bar */}
      <form className="card" style={{ marginBottom: 22 }} onSubmit={handleGenerate}>
        <div className="grid-3">
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="fc-mat">
              Study Material
            </label>
            <select
              id="fc-mat"
              className="select"
              value={selectedMaterialId}
              onChange={(e) => setSelectedMaterialId(e.target.value)}
            >
              <option value="">-- Choose material --</option>
              {materials.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.title}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="fc-topic">
              Focus Topic (Optional)
            </label>
            <input
              id="fc-topic"
              className="input"
              placeholder="e.g. Key Definitions"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="fc-count">
              Number of Cards
            </label>
            <div style={{ display: 'flex', gap: 10 }}>
              <input
                id="fc-count"
                type="number"
                min={3}
                max={20}
                className="input"
                value={count}
                onChange={(e) => setCount(e.target.value)}
              />
              <button
                type="submit"
                className="btn btn-primary"
                disabled={generating || !selectedMaterialId}
                style={{ whiteSpace: 'nowrap' }}
              >
                {generating ? (
                  <span className="spinner" style={{ width: 16, height: 16 }} />
                ) : (
                  <Sparkles size={16} />
                )}
                Generate
              </button>
            </div>
          </div>
        </div>
        {error && (
          <div className="alert-banner alert-danger" style={{ marginTop: 14, marginBottom: 0 }}>
            {error}
          </div>
        )}
      </form>

      {visibleCards.length === 0 ? (
        <EmptyState
          icon={Layers}
          title="No flashcards yet"
          description="Select a study material above and generate interactive flashcards to start practicing."
        />
      ) : (
        <>
          {/* Progress & Deck Controls */}
          <div className="card" style={{ marginBottom: 22 }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 12, marginBottom: 12 }}>
              <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
                <span className="badge badge-purple">Total: {visibleCards.length}</span>
                <span className="badge badge-success">Known: {knownCount}</span>
                <span className="badge badge-warning">Need Revision: {revCount}</span>
              </div>

              <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                <select
                  className="select"
                  style={{ width: 'auto', padding: '6px 12px', fontSize: '0.84rem' }}
                  value={filterMaterial}
                  onChange={(e) => {
                    setFilterMaterial(e.target.value);
                    setCurrentIdx(0);
                    setFlipped(false);
                  }}
                >
                  <option value="">All Materials</option>
                  {materials.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.title}
                    </option>
                  ))}
                </select>
                <button type="button" className="btn btn-secondary btn-sm" onClick={handleShuffle}>
                  <Shuffle size={14} /> Shuffle
                </button>
              </div>
            </div>

            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${masteryPct}%` }} />
            </div>
          </div>

          {/* Interactive Flip Card */}
          {currentCard && (
            <div>
              <div
                className="flashcard-scene"
                onClick={() => setFlipped((f) => !f)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => (e.key === ' ' || e.key === 'Enter') && setFlipped((f) => !f)}
                aria-label="Flashcard, click to flip"
              >
                <div className={`flashcard-card ${flipped ? 'is-flipped' : ''}`}>
                  {/* Front */}
                  <div className="flashcard-face">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span className="badge badge-purple">{currentCard.topic}</span>
                      <div style={{ display: 'flex', gap: 8 }}>
                        <span className="badge badge-blue">{currentCard.difficulty}</span>
                        {currentCard.status === 'known' && (
                          <span className="badge badge-success">Known</span>
                        )}
                        {currentCard.status === 'needs_revision' && (
                          <span className="badge badge-warning">Needs Revision</span>
                        )}
                      </div>
                    </div>

                    <div style={{ textAlign: 'center', padding: '0 12px' }}>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginBottom: 8 }}>
                        QUESTION • CARD {currentIdx + 1} OF {visibleCards.length}
                      </div>
                      <p style={{ fontSize: '1.24rem', fontWeight: 600 }}>{currentCard.question}</p>
                    </div>

                    <div style={{ textAlign: 'center', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                      Click card or &ldquo;Show Answer&rdquo; to flip
                    </div>
                  </div>

                  {/* Back */}
                  <div className="flashcard-face flashcard-back">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span className="badge badge-blue">ANSWER</span>
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                        {currentCard.material_title}
                      </span>
                    </div>

                    <div style={{ textAlign: 'center', padding: '0 12px' }}>
                      <p style={{ fontSize: '1.15rem', lineHeight: 1.6 }}>{currentCard.answer}</p>
                    </div>

                    <div style={{ textAlign: 'center', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                      Click card to view question again
                    </div>
                  </div>
                </div>
              </div>

              {/* Navigation & Rating Controls */}
              <div
                style={{
                  maxWidth: 680,
                  margin: '20px auto 0',
                  display: 'flex',
                  flexWrap: 'wrap',
                  justifyContent: 'space-between',
                  gap: 10,
                }}
              >
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    disabled={currentIdx === 0}
                    onClick={() => {
                      setCurrentIdx((i) => Math.max(0, i - 1));
                      setFlipped(false);
                    }}
                  >
                    <ChevronLeft size={16} /> Previous
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => setFlipped((f) => !f)}
                  >
                    <Eye size={16} /> {flipped ? 'Show Question' : 'Show Answer'}
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    disabled={currentIdx >= visibleCards.length - 1}
                    onClick={() => {
                      setCurrentIdx((i) => Math.min(visibleCards.length - 1, i + 1));
                      setFlipped(false);
                    }}
                  >
                    Next <ChevronRight size={16} />
                  </button>
                </div>

                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ borderColor: 'rgba(245, 158, 11, 0.4)', color: '#fcd34d' }}
                    onClick={() => handleMarkStatus('needs_revision')}
                  >
                    <RotateCcw size={15} /> Need Revision
                  </button>
                  <button
                    type="button"
                    className="btn btn-success"
                    onClick={() => handleMarkStatus('known')}
                  >
                    <CheckCircle2 size={15} /> Mark as Known
                  </button>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
