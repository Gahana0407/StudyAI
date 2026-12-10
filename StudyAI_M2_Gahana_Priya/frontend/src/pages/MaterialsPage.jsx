import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BookOpen,
  FileText,
  FileUp,
  Trash2,
  Type,
  UploadCloud,
} from 'lucide-react';
import { extractApiError, materialsApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import LoadingSpinner from '../components/LoadingSpinner';
import EmptyState from '../components/EmptyState';

const ALLOWED_EXTS = ['pdf', 'docx', 'txt'];
const MAX_SIZE_BYTES = 10 * 1024 * 1024;

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  const kb = bytes / 1024;
  return kb < 1024 ? `${kb.toFixed(1)} KB` : `${(kb / 1024).toFixed(2)} MB`;
}

export default function MaterialsPage() {
  const { showToast } = useToast();
  const fileInputRef = useRef(null);

  const [materials, setMaterials] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploadMode, setUploadMode] = useState('file'); // 'file' | 'paste'
  const [dragActive, setDragActive] = useState(false);

  const [selectedFile, setSelectedFile] = useState(null);
  const [title, setTitle] = useState('');
  const [subject, setSubject] = useState('');
  const [pastedText, setPastedText] = useState('');
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [formError, setFormError] = useState('');

  const loadMaterials = async () => {
    setLoading(true);
    try {
      const res = await materialsApi.list();
      setMaterials(res.data.materials || []);
    } catch (err) {
      showToast(extractApiError(err, 'Failed to fetch materials.'), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMaterials();
  }, []);

  const validateAndSelectFile = (file) => {
    setFormError('');
    if (!file) return;
    const ext = file.name.split('.').pop()?.toLowerCase() || '';
    if (!ALLOWED_EXTS.includes(ext)) {
      setFormError('Invalid file format. Please upload a PDF, DOCX, or TXT file.');
      setSelectedFile(null);
      return;
    }
    if (file.size === 0) {
      setFormError('Selected file is empty (0 bytes).');
      setSelectedFile(null);
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      setFormError('File exceeds the 10 MB maximum size limit.');
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
    if (!title) {
      setTitle(file.name.replace(/\.[^/.]+$/, '').replace(/[_-]+/g, ' '));
    }
  };

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    setFormError('');

    if (uploadMode === 'file') {
      if (!selectedFile) {
        setFormError('Please select or drop a PDF, DOCX, or TXT file.');
        return;
      }
      const fd = new FormData();
      fd.append('file', selectedFile);
      if (title.trim()) fd.append('title', title.trim());
      if (subject.trim()) fd.append('subject', subject.trim());

      setUploading(true);
      setUploadProgress(0);
      try {
        await materialsApi.uploadFile(fd, (evt) => {
          if (evt.total) {
            setUploadProgress(Math.round((evt.loaded / evt.total) * 100));
          }
        });
        showToast('Material uploaded and text extracted!', 'success');
        setSelectedFile(null);
        setTitle('');
        setSubject('');
        setUploadProgress(0);
        await loadMaterials();
      } catch (err) {
        setFormError(extractApiError(err, 'Failed to process uploaded file.'));
      } finally {
        setUploading(false);
      }
    } else {
      if (pastedText.trim().length < 20) {
        setFormError('Please paste at least 20 characters of study material.');
        return;
      }
      setUploading(true);
      try {
        await materialsApi.uploadText({
          title: title.trim() || 'Pasted Study Notes',
          subject: subject.trim() || 'General',
          text: pastedText.trim(),
        });
        showToast('Study notes saved!', 'success');
        setTitle('');
        setSubject('');
        setPastedText('');
        await loadMaterials();
      } catch (err) {
        setFormError(extractApiError(err, 'Failed to save pasted study notes.'));
      } finally {
        setUploading(false);
      }
    }
  };

  const handleDelete = async (id, matTitle) => {
    if (!window.confirm(`Delete "${matTitle}"? This action cannot be undone.`)) return;
    try {
      await materialsApi.remove(id);
      setMaterials((prev) => prev.filter((m) => m.id !== id));
      showToast('Material deleted.', 'info');
    } catch (err) {
      showToast(extractApiError(err, 'Failed to delete material.'), 'error');
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Study Materials</h1>
          <p className="page-subtitle">
            Upload PDF, DOCX, or TXT notes or paste study text directly for AI processing.
          </p>
        </div>
      </div>

      {/* Upload Form Card */}
      <div className="card" style={{ marginBottom: 26 }}>
        <div style={{ display: 'flex', gap: 10, marginBottom: 18 }}>
          <button
            type="button"
            className={`btn btn-sm ${uploadMode === 'file' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => {
              setUploadMode('file');
              setFormError('');
            }}
          >
            <FileUp size={15} /> Upload Document
          </button>
          <button
            type="button"
            className={`btn btn-sm ${uploadMode === 'paste' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => {
              setUploadMode('paste');
              setFormError('');
            }}
          >
            <Type size={15} /> Paste Text
          </button>
        </div>

        {formError && <div className="alert-banner alert-danger">{formError}</div>}

        <form onSubmit={handleUploadSubmit}>
          <div className="grid-2">
            <div className="form-group">
              <label className="form-label" htmlFor="mat-title">
                Material Title
              </label>
              <input
                id="mat-title"
                className="input"
                placeholder="e.g. Chapter 4: Cellular Respiration"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="mat-subject">
                Subject / Course
              </label>
              <input
                id="mat-subject"
                className="input"
                placeholder="e.g. Biology, Operating Systems"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
              />
            </div>
          </div>

          {uploadMode === 'file' ? (
            <div style={{ marginBottom: 16 }}>
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.txt"
                style={{ display: 'none' }}
                onChange={(e) => validateAndSelectFile(e.target.files?.[0])}
              />
              <div
                className={`dropzone ${dragActive ? 'active' : ''}`}
                onClick={() => fileInputRef.current?.click()}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragActive(true);
                }}
                onDragLeave={() => setDragActive(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragActive(false);
                  validateAndSelectFile(e.dataTransfer.files?.[0]);
                }}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => e.key === 'Enter' && fileInputRef.current?.click()}
              >
                <UploadCloud size={36} color="#a78bfa" style={{ marginBottom: 8 }} />
                <p style={{ fontWeight: 600 }}>
                  {selectedFile
                    ? `Selected: ${selectedFile.name} (${formatBytes(selectedFile.size)})`
                    : 'Drag & drop PDF, DOCX, or TXT here, or click to browse'}
                </p>
                <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: 4 }}>
                  Maximum file size: 10 MB
                </p>
              </div>
              {uploading && uploadProgress > 0 && (
                <div style={{ marginTop: 12 }}>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${uploadProgress}%` }} />
                  </div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                    Uploading &amp; extracting text... {uploadProgress}%
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="form-group">
              <label className="form-label" htmlFor="mat-paste">
                Paste Study Notes
              </label>
              <textarea
                id="mat-paste"
                className="textarea"
                rows={7}
                placeholder="Paste lecture notes, textbook excerpts, or revision outlines here..."
                value={pastedText}
                onChange={(e) => setPastedText(e.target.value)}
              />
            </div>
          )}

          <button type="submit" className="btn btn-primary" disabled={uploading}>
            {uploading ? (
              <>
                <span className="spinner" style={{ width: 16, height: 16 }} />
                Processing Material...
              </>
            ) : (
              <>
                <UploadCloud size={16} /> Save &amp; Extract Material
              </>
            )}
          </button>
        </form>
      </div>

      {/* Saved Materials List */}
      <h2 style={{ fontSize: '1.15rem', fontWeight: 700, marginBottom: 14 }}>
        Your Library ({materials.length})
      </h2>

      {loading ? (
        <LoadingSpinner label="Loading your materials..." />
      ) : materials.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No study materials yet"
          description="Upload a PDF, DOCX, or TXT document above—or paste your notes—to unlock AI summaries, flashcards, and quizzes."
        />
      ) : (
        <div className="grid-3">
          {materials.map((mat) => (
            <div key={mat.id} className="card card-hover" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                <div>
                  <span className="badge badge-purple" style={{ marginBottom: 8 }}>
                    {mat.file_type.toUpperCase()}
                  </span>
                  <h3 style={{ fontSize: '1.04rem', fontWeight: 700 }}>{mat.title}</h3>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    {mat.subject} • {mat.word_count} words • {formatBytes(mat.file_size)}
                  </div>
                </div>
                <button
                  type="button"
                  className="btn-icon"
                  onClick={() => handleDelete(mat.id, mat.title)}
                  title="Delete material"
                  aria-label={`Delete ${mat.title}`}
                >
                  <Trash2 size={16} color="#f87171" />
                </button>
              </div>

              <p style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', flex: 1 }}>
                {mat.preview || mat.extracted_text?.slice(0, 180)}
              </p>

              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                <Link to={`/materials/${mat.id}`} className="btn btn-secondary btn-sm">
                  <FileText size={14} /> View Details
                </Link>
                <Link to={`/summaries?materialId=${mat.id}`} className="btn btn-primary btn-sm">
                  Summarize
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
