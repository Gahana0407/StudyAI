import React, { useEffect, useState } from 'react';
import {
  CalendarDays,
  CheckCircle2,
  Circle,
  Clock,
  RefreshCw,
  Sparkles,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { extractApiError, scheduleApi } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import EmptyState from '../components/EmptyState';

export default function StudyPlannerPage() {
  const { user } = useAuth();
  const { showToast } = useToast();

  const [schedule, setSchedule] = useState(null);
  const [dailyHours, setDailyHours] = useState(user?.daily_study_hours || 2);
  const [examDate, setExamDate] = useState(user?.target_exam_date || '');
  const [filterMode, setFilterMode] = useState('all'); // 'all' | 'pending' | 'completed'

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    setLoading(true);
    scheduleApi
      .get()
      .then((res) => setSchedule(res.data.schedule))
      .catch((err) => showToast(extractApiError(err, 'Failed to load study schedule.'), 'error'))
      .finally(() => setLoading(false));
  }, []);

  const handleGenerate = async (e) => {
    e?.preventDefault();
    setGenerating(true);
    try {
      const res = await scheduleApi.generate({
        daily_hours: Number(dailyHours),
        exam_date: examDate,
      });
      setSchedule(res.data.schedule);
      showToast(
        res.data.schedule.generation_mode === 'groq_ai'
          ? 'AI 7-day study schedule generated!'
          : 'Rule-based 7-day study schedule generated!',
        'success'
      );
    } catch (err) {
      showToast(extractApiError(err, 'Failed to generate study schedule.'), 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleToggleTask = async (taskId, currentCompleted) => {
    if (!schedule) return;
    try {
      const res = await scheduleApi.toggleTask(schedule.id, taskId, !currentCompleted);
      setSchedule(res.data.schedule);
      showToast(
        !currentCompleted ? 'Day marked completed!' : 'Marked as pending.',
        !currentCompleted ? 'success' : 'info'
      );
    } catch (err) {
      showToast(extractApiError(err, 'Failed to update task.'), 'error');
    }
  };

  if (loading) return <LoadingSpinner label="Loading your adaptive study planner..." />;

  const days = schedule?.days || [];
  const completedCount = days.filter((d) => d.completed).length;
  const pct = days.length ? Math.round((completedCount / days.length) * 100) : 0;

  const filteredDays = days.filter((d) => {
    if (filterMode === 'completed') return d.completed;
    if (filterMode === 'pending') return !d.completed;
    return true;
  });

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Adaptive 7-Day Study Planner</h1>
          <p className="page-subtitle">
            Prioritizes your weak topics and quiz performance into daily study &amp; revision goals.
          </p>
        </div>
      </div>

      {/* Configuration & Generate Card */}
      <form className="card" style={{ marginBottom: 22 }} onSubmit={handleGenerate}>
        <div className="grid-3" style={{ alignItems: 'end' }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="sch-hours">
              Daily Available Study Time (Hours)
            </label>
            <input
              id="sch-hours"
              type="number"
              min={0.5}
              max={12}
              step={0.5}
              className="input"
              value={dailyHours}
              onChange={(e) => setDailyHours(e.target.value)}
            />
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="sch-exam">
              Target Exam Date (Optional)
            </label>
            <input
              id="sch-exam"
              type="date"
              className="input"
              value={examDate}
              onChange={(e) => setExamDate(e.target.value)}
            />
          </div>

          <div style={{ display: 'flex', gap: 10 }}>
            <button type="submit" className="btn btn-primary" disabled={generating} style={{ flex: 1 }}>
              {generating ? (
                <>
                  <span className="spinner" style={{ width: 16, height: 16 }} /> Building Plan...
                </>
              ) : schedule ? (
                <>
                  <RefreshCw size={16} /> Regenerate 7-Day Plan
                </>
              ) : (
                <>
                  <Sparkles size={16} /> Generate 7-Day Plan
                </>
              )}
            </button>
          </div>
        </div>
      </form>

      {!schedule ? (
        <EmptyState
          icon={CalendarDays}
          title="No study schedule generated yet"
          description="Set your daily available study hours above and click Generate 7-Day Plan to build your personalized schedule."
        />
      ) : (
        <>
          {/* Progress Bar & Filter */}
          <div className="card" style={{ marginBottom: 22 }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 12, marginBottom: 12 }}>
              <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
                <span className="badge badge-purple">
                  Completed: {completedCount} / {days.length} days ({pct}%)
                </span>
                <span className="badge badge-blue">
                  Mode:{' '}
                  {schedule.generation_mode === 'groq_ai'
                    ? 'Groq AI Adaptive'
                    : 'Rule-Based Fallback'}
                </span>
              </div>

              <div style={{ display: 'flex', gap: 6 }}>
                {['all', 'pending', 'completed'].map((mode) => (
                  <button
                    key={mode}
                    type="button"
                    className={`btn btn-sm ${filterMode === mode ? 'btn-primary' : 'btn-secondary'}`}
                    onClick={() => setFilterMode(mode)}
                  >
                    {mode.charAt(0).toUpperCase() + mode.slice(1)}
                  </button>
                ))}
              </div>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${pct}%` }} />
            </div>
          </div>

          {/* 7-Day Cards Grid */}
          <div className="grid-2">
            {filteredDays.map((day) => (
              <div
                key={day.id}
                className="card"
                style={{
                  opacity: day.completed ? 0.85 : 1,
                  borderColor: day.completed
                    ? 'rgba(16, 185, 129, 0.4)'
                    : 'var(--border-subtle)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 10, marginBottom: 12 }}>
                  <div>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 4 }}>
                      <span className="badge badge-purple">{day.day_label}</span>
                      <span
                        className={`badge ${
                          day.priority === 'High'
                            ? 'badge-danger'
                            : day.priority === 'Medium'
                            ? 'badge-warning'
                            : 'badge-blue'
                        }`}
                      >
                        {day.priority} Priority
                      </span>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                        <Clock size={12} /> {day.duration_minutes} min
                      </span>
                    </div>
                    <h3
                      style={{
                        fontSize: '1.08rem',
                        fontWeight: 700,
                        textDecoration: day.completed ? 'line-through' : 'none',
                      }}
                    >
                      {day.topic}
                    </h3>
                  </div>

                  <button
                    type="button"
                    className={`btn btn-sm ${day.completed ? 'btn-success' : 'btn-secondary'}`}
                    onClick={() => handleToggleTask(day.id, day.completed)}
                  >
                    {day.completed ? (
                      <>
                        <CheckCircle2 size={15} /> Done
                      </>
                    ) : (
                      <>
                        <Circle size={15} /> Mark Done
                      </>
                    )}
                  </button>
                </div>

                <div style={{ display: 'grid', gap: 8, fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
                  <div>
                    <strong style={{ color: 'var(--text-primary)' }}>Learning Activity: </strong>
                    {day.learning_activity}
                  </div>
                  <div>
                    <strong style={{ color: '#93c5fd' }}>Revision Task: </strong>
                    {day.revision_task}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
