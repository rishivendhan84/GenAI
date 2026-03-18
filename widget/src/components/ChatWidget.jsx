import React, { useState, useRef, useEffect } from 'react';
import { useChat } from '../hooks/useChat';
import MessageBubble from './MessageBubble';
import ProductCard from './ProductCard';
import QuickReplies from './QuickReplies';

const QUICK_REPLIES = [
  { label: '🔍 Find My Match', text: 'Help me find the right hair extensions' },
  { label: '📦 Track Order', text: 'I want to track my order' },
  { label: '↩️ Return Policy', text: 'What is your return policy?' },
  { label: '⭐ Pro-Access', text: 'How do I get Pro-Access?' },
  { label: '✂️ Custom Order', text: 'Tell me about custom orders' },
];

export default function ChatWidget({ apiUrl }) {
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const { messages, isLoading, isStreaming, sendMessage, clearChat } = useChat(apiUrl);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Focus input when opened
  useEffect(() => {
    if (isOpen) inputRef.current?.focus();
  }, [isOpen]);

  // Proactive trigger: show bubble after 30s
  useEffect(() => {
    const timer = setTimeout(() => {
      const bubble = document.querySelector('.hc-chat-bubble');
      if (bubble) bubble.classList.add('hc-pulse');
    }, 30000);
    return () => clearTimeout(timer);
  }, []);

  const handleSend = () => {
    if (!input.trim()) return;
    sendMessage(input);
    setInput('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (!isOpen) {
    return (
      <button
        className="hc-chat-bubble"
        onClick={() => setIsOpen(true)}
        aria-label="Open chat"
      >
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#C4A77D" strokeWidth="2">
          <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z" />
        </svg>
      </button>
    );
  }

  return (
    <div className="hc-chat-window">
      {/* Header */}
      <div style={{
        background: 'linear-gradient(135deg, #000, #1a1a1a)',
        padding: '16px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}>
        <div>
          <div style={{ color: '#C4A77D', fontWeight: 700, fontSize: '16px' }}>
            Hair & Compounds
          </div>
          <div style={{ color: '#FFF8F0', fontSize: '12px', opacity: 0.8 }}>
            AI Assistant • Online
          </div>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          <button
            onClick={clearChat}
            style={{ background: 'none', border: 'none', color: '#C4A77D', cursor: 'pointer', fontSize: '14px' }}
            title="Clear chat"
          >
            🗑️
          </button>
          <button
            onClick={() => setIsOpen(false)}
            style={{ background: 'none', border: 'none', color: '#C4A77D', cursor: 'pointer', fontSize: '20px' }}
            title="Minimize"
          >
            ×
          </button>
        </div>
      </div>

      {/* Messages */}
      <div
        className="hc-messages-container"
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '16px',
          display: 'flex',
          flexDirection: 'column',
          gap: '12px',
        }}
      >
        {messages.length === 0 && (
          <div style={{ textAlign: 'center', padding: '20px', color: '#666' }}>
            <div style={{ fontSize: '32px', marginBottom: '8px' }}>💇</div>
            <div style={{ fontWeight: 600, marginBottom: '4px' }}>
              Welcome to Hair & Compounds!
            </div>
            <div style={{ fontSize: '14px' }}>
              How can I help you today?
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <MessageBubble
            key={i}
            role={msg.role}
            content={msg.content}
            isStreaming={isStreaming && i === messages.length - 1 && msg.role === 'assistant'}
          />
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Quick Replies */}
      {messages.length === 0 && (
        <QuickReplies
          replies={QUICK_REPLIES}
          onSelect={(text) => sendMessage(text)}
        />
      )}

      {/* Input */}
      <div style={{
        padding: '12px 16px',
        borderTop: '1px solid #e5e5e5',
        background: '#fff',
        display: 'flex',
        gap: '8px',
        alignItems: 'flex-end',
      }}>
        <textarea
          ref={inputRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask about hair extensions..."
          rows={1}
          style={{
            flex: 1,
            border: '1px solid #ddd',
            borderRadius: '8px',
            padding: '10px 12px',
            fontSize: '14px',
            resize: 'none',
            outline: 'none',
            fontFamily: 'inherit',
            maxHeight: '80px',
          }}
          disabled={isLoading}
        />
        <button
          onClick={handleSend}
          disabled={isLoading || !input.trim()}
          style={{
            background: isLoading || !input.trim() ? '#ccc' : '#000',
            color: '#C4A77D',
            border: 'none',
            borderRadius: '8px',
            padding: '10px 16px',
            cursor: isLoading || !input.trim() ? 'not-allowed' : 'pointer',
            fontWeight: 600,
          }}
        >
          {isLoading ? '...' : 'Send'}
        </button>
      </div>

      {/* Feedback & Escalation */}
      <div style={{
        padding: '8px 16px',
        background: '#f9f9f9',
        borderTop: '1px solid #eee',
        display: 'flex',
        justifyContent: 'space-between',
        fontSize: '12px',
      }}>
        <a
          href="https://www.haircompounds.com/pages/contact-hc"
          target="_blank"
          rel="noopener noreferrer"
          style={{ color: '#666', textDecoration: 'none' }}
        >
          💬 Talk to a human
        </a>
        <span style={{ color: '#999' }}>Powered by H&C AI</span>
      </div>
    </div>
  );
}
