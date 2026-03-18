import React from 'react';
import ReactDOM from 'react-dom/client';
import ChatWidget from './components/ChatWidget';
import './styles/index.css';

// Mount the widget into the DOM
const containerId = 'hc-chat-widget-root';
let container = document.getElementById(containerId);

if (!container) {
  container = document.createElement('div');
  container.id = containerId;
  document.body.appendChild(container);
}

const apiUrl = container.dataset.apiUrl || window.HC_CHAT_API_URL || '';

ReactDOM.createRoot(container).render(
  <React.StrictMode>
    <ChatWidget apiUrl={apiUrl} />
  </React.StrictMode>
);
