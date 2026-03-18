import React from 'react';

export default function MessageBubble({ role, content, isStreaming }) {
  const isUser = role === 'user';

  return (
    <div style={{
      display: 'flex',
      justifyContent: isUser ? 'flex-end' : 'flex-start',
    }}>
      <div style={{
        maxWidth: '80%',
        padding: '10px 14px',
        borderRadius: isUser ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
        background: isUser ? '#000' : '#fff',
        color: isUser ? '#FFF8F0' : '#1a1a1a',
        border: isUser ? 'none' : '1px solid #e5e5e5',
        fontSize: '14px',
        lineHeight: '1.5',
        boxShadow: '0 1px 3px rgba(0,0,0,0.08)',
        wordBreak: 'break-word',
      }}>
        {content || (
          <span style={{ color: '#999' }}>
            <span className="hc-typing-cursor"></span>
          </span>
        )}
        {isStreaming && content && (
          <span className="hc-typing-cursor"></span>
        )}
      </div>
    </div>
  );
}
