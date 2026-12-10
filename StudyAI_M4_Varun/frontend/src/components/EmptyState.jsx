import React from 'react';

export default function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="empty-state card">
      {Icon && <Icon size={42} strokeWidth={1.5} />}
      <h3 style={{ color: 'var(--text-primary)', fontSize: '1.08rem', marginBottom: 6 }}>
        {title}
      </h3>
      <p style={{ maxWidth: 440, margin: '0 auto 18px', fontSize: '0.9rem' }}>
        {description}
      </p>
      {action}
    </div>
  );
}
