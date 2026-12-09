import React from 'react';

export default function LoadingSpinner({ label = 'Loading...' }) {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 12,
        padding: '32px 16px',
        color: 'var(--text-secondary)',
      }}
    >
      <div className="spinner" style={{ width: 30, height: 30, borderWidth: 3 }} />
      <span style={{ fontSize: '0.9rem' }}>{label}</span>
    </div>
  );
}
