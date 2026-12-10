import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Check, Copy, FileText, RefreshCw, Sparkles } from 'lucide-react';
import { extractApiError, materialsApi, summariesApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import LoadingSpinner from '../components/LoadingSpinner';
import EmptyState from '../components/EmptyState';

export default function SummariesPage() {
  const [searchParams] = useSearchParams();
  const { showToast } = useToast();

  const [materials, setMaterials] = useState([]);
  const [summaries, setSummaries] = useState([]);
  const [selectedMaterialId, setSelectedMaterialId] = useState(
    searchParams.get('materialId') || ''
  );
  const [activeSummary, setActiveSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [matRes, sumRes] = await Promise.all([
        materialsApi.list(),
        summariesApi.list(),
      ]);
      const matList = matRes.data.materials || [];
      const sumList = sumRes.data.summaries || [];
      setMaterials(matList);
      setSummaries(sumList);
      if (!selectedMaterialId && matList.length > 0) {
        setSelectedMaterialId(matList[0].id);
      }
      if (sumList.length > 0 && !activeSummary) {
        setActiveSummary(sumList[0]);
      }
    } catch (err) {
      setError(extractApiError(err, 'Failed to load summaries.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleGenerate = async () => {
    if (!selectedMaterialId) {
      setError('Please select a study material first.');
      return;
    }
    setError('');
    setGenerating(true);
    try {
      const res = await summariesApi.generate(selectedMaterialId);
      const created = res.data.summary;
      setSummaries((prev) => [created, ...prev]);
      setActiveSummary(created);
      showToast('Structured AI summary generated and saved!', 'success');
    } catch (err) {
      const msg = extractApiError(err, 'Failed to generate AI summary.');
      setError(msg);
      showToast(msg, 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleCopy = async () => {
    if (!activeSummary) return;
    const text = [
      `# ${activeSummary.material_title} — AI Study Summary`,
      `\n## Topic Overview\n${activeSummary.topic_overview}`,
      `\n## Important Concepts\n${(activeSummary.important_concepts || []).map((c) => `- ${c}`).join('\n')}`,
      `\n## Key Definitions\n${(activeSummary.key_definitions || []).map((d) => `- ${d.term}: ${d.definition}`).join('\n')}`,
      `\n## Main Principles\n${(activeSummary.main_principles || []).map((p) => `- ${p}`).join('\n')}`,
      `\n## Important Points\n${(activeSummary.important_points || []).map((p) => `- ${p}`).join('\n')}`,
      `\n## Short Revision Notes\n${(activeSummary.short_revision_notes || []).map((n) => `- ${n}`).join('\n')}`,
      `\n## Conclusion\n${activeSummary.conclusion}`,
    ].join('\n');

    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      showToast('Summary copied to clipboard!', 'success');
      setTimeout(() => setCopied(false), 2000);
    } catch {
      showToast('Clipboard permission denied by browser.', 'error');
    }
  };

  if (loading) return <LoadingSpinner label="Loading AI summaries..." />;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">AI Summaries</h1>
          <p className="page-subtitle">
            Convert uploaded documents into structured 7-part study guides powered by Groq AI.
          </p>
        </div>
      </div>

      {/* Generator Controls */}
      <div className="card" style={{ marginBottom: 22 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14, alignItems: 'flex-end' }}>
          <div className="form-group" style={{ flex: 1, minWidth: 240, marginBottom: 0 }}>
            <label className="form-label" htmlFor="sum-material">
              Select Study Material
            </label>
            <select
              id="sum-material"
              className="select"
              value={selectedMaterialId}
              onChange={(e) => setSelectedMaterialId(e.target.value)}
            >
              <option value="">-- Choose a material --</option>
              {materials.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.title} ({m.subject})
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            className="btn btn-primary"
            onClick={handleGenerate}
            disabled={generating || !selectedMaterialId}
          >
            {generating ? (
              <>
                <span className="spinner" style={{ width: 16, height: 16 }} /> Generating Summary...
              </>
            ) : (
              <>
                <Sparkles size={16} /> Generate Summary
              </>
            )}
          </button>

          {activeSummary && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleGenerate}
              disabled={generating || !selectedMaterialId}
            >
              <RefreshCw size={15} /> Regenerate
            </button>
          )}
        </div>

        {error && (
          <div className="alert-banner alert-danger" style={{ marginTop: 16, marginBottom: 0 }}>
            {error}
          </div>
        )}
      </div>

      {summaries.length === 0 && !generating ? (
        <EmptyState
          icon={FileText}
          title="No AI summaries yet"
          description="Select one of your uploaded study materials above and click Generate Summary."
        />
      ) : (
        <div className="summaries-grid">
          {/* Saved Summaries Sidebar */}
          <div className="card" style={{ alignSelf: 'start' }}>
            <div className="card-title">Saved Summaries ({summaries.length})</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {summaries.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setActiveSummary(s)}
                  style={{
                    textAlign: 'left',
                    padding: '10px 12px',
                    borderRadius: 10,
                    border:
                      activeSummary?.id === s.id
                        ? '1px solid rgba(124, 58, 237, 0.55)'
                        : '1px solid var(--border-subtle)',
                    background:
                      activeSummary?.id === s.id
                        ? 'rgba(124, 58, 237, 0.16)'
                        : 'var(--bg-secondary)',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>{s.material_title}</div>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                    {new Date(s.created_at).toLocaleDateString()}
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Active Summary Viewer */}
          {activeSummary && (
            <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
                <div>
                  <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>{activeSummary.material_title}</h2>
                  <span className="badge badge-purple" style={{ marginTop: 4 }}>
                    Model: {activeSummary.model_used}
                  </span>
                </div>
                <button type="button" className="btn btn-secondary btn-sm" onClick={handleCopy}>
                  {copied ? <Check size={15} color="#10b981" /> : <Copy size={15} />}
                  {copied ? 'Copied' : 'Copy Summary'}
                </button>
              </div>

              <SummarySection title="1. Topic Overview" text={activeSummary.topic_overview} />
              <SummaryList title="2. Important Concepts" items={activeSummary.important_concepts} />
              <div>
                <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: 8, color: '#c4b5fd' }}>
                  3. Key Definitions
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {(activeSummary.key_definitions || []).map((d, i) => (
                    <div
                      key={i}
                      style={{
                        padding: '10px 14px',
                        borderRadius: 10,
                        background: 'var(--bg-secondary)',
                        border: '1px solid var(--border-subtle)',
                      }}
                    >
                      <strong style={{ color: '#93c5fd' }}>{d.term}: </strong>
                      <span style={{ color: 'var(--text-secondary)' }}>{d.definition}</span>
                    </div>
                  ))}
                </div>
              </div>
              <SummaryList title="4. Main Principles" items={activeSummary.main_principles} />
              <SummaryList title="5. Important Points" items={activeSummary.important_points} />
              <SummaryList title="6. Short Revision Notes" items={activeSummary.short_revision_notes} />
              <SummarySection title="7. Conclusion" text={activeSummary.conclusion} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function SummarySection({ title, text }) {
  if (!text) return null;
  return (
    <div>
      <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: 6, color: '#c4b5fd' }}>
        {title}
      </h3>
      <p style={{ color: 'var(--text-secondary)', lineHeight: 1.65 }}>{text}</p>
    </div>
  );
}

function SummaryList({ title, items }) {
  if (!items || items.length === 0) return null;
  return (
    <div>
      <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: 8, color: '#c4b5fd' }}>
        {title}
      </h3>
      <ul style={{ paddingLeft: 20, color: 'var(--text-secondary)', display: 'grid', gap: 6 }}>
        {items.map((item, idx) => (
          <li key={idx}>{item}</li>
        ))}
      </ul>
    </div>
  );
}
