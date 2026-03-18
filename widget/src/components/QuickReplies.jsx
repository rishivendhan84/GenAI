import React from 'react';

export default function QuickReplies({ replies, onSelect }) {
  return (
    <div style={{
      padding: '8px 16px 12px',
      display: 'flex',
      flexWrap: 'wrap',
      gap: '6px',
    }}>
      {replies.map((reply, i) => (
        <button
          key={i}
          onClick={() => onSelect(reply.text)}
          style={{
            background: '#fff',
            border: '1px solid #C4A77D',
            borderRadius: '20px',
            padding: '6px 12px',
            fontSize: '12px',
            cursor: 'pointer',
            color: '#1a1a1a',
            whiteSpace: 'nowrap',
            transition: 'background 0.2s',
          }}
          onMouseEnter={(e) => e.target.style.background = '#FFF8F0'}
          onMouseLeave={(e) => e.target.style.background = '#fff'}
        >
          {reply.label}
        </button>
      ))}
    </div>
  );
}
