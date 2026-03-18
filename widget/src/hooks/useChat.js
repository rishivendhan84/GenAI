import { useState, useCallback, useRef } from 'react';

const SESSION_KEY = 'hc_chat_session_id';

function getSessionId() {
  let id = localStorage.getItem(SESSION_KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(SESSION_KEY, id);
  }
  return id;
}

export function useChat(apiUrl) {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const sessionId = useRef(getSessionId());
  const abortRef = useRef(null);

  const sendMessage = useCallback(async (text) => {
    if (!text.trim() || isLoading) return;

    const userMsg = { role: 'user', content: text };
    setMessages(prev => [...prev, userMsg]);
    setIsLoading(true);
    setIsStreaming(true);

    // Add placeholder for assistant response
    const assistantMsg = { role: 'assistant', content: '' };
    setMessages(prev => [...prev, assistantMsg]);

    try {
      abortRef.current = new AbortController();

      const response = await fetch(`${apiUrl}/api/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          session_id: sessionId.current,
        }),
        signal: abortRef.current.signal,
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let fullResponse = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n').filter(l => l.startsWith('data: '));

        for (const line of lines) {
          const data = line.replace('data: ', '');
          if (data === '[DONE]') {
            setIsStreaming(false);
            continue;
          }
          try {
            const parsed = JSON.parse(data);
            fullResponse += parsed.token;
            setMessages(prev => {
              const updated = [...prev];
              updated[updated.length - 1] = {
                role: 'assistant',
                content: fullResponse,
              };
              return updated;
            });
          } catch (e) {
            // Skip malformed chunks
          }
        }
      }
    } catch (error) {
      if (error.name !== 'AbortError') {
        setMessages(prev => {
          const updated = [...prev];
          updated[updated.length - 1] = {
            role: 'assistant',
            content: 'Sorry, I encountered an issue. Please try again or contact us at haircompounds.com/pages/contact-hc',
          };
          return updated;
        });
      }
    } finally {
      setIsLoading(false);
      setIsStreaming(false);
    }
  }, [apiUrl, isLoading]);

  const stopStreaming = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort();
    }
  }, []);

  const clearChat = useCallback(() => {
    setMessages([]);
    const newId = crypto.randomUUID();
    sessionId.current = newId;
    localStorage.setItem(SESSION_KEY, newId);
  }, []);

  return { messages, isLoading, isStreaming, sendMessage, stopStreaming, clearChat };
}
