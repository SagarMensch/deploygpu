'use client';

import { useState, useRef, useEffect } from 'react';
import { streamQuery } from '../../lib/api';

export default function ChatPage() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [citations, setCitations] = useState([]);
  const messagesEndRef = useRef(null);

  const exampleQueries = [
    'What are our top 3 recurring root causes in the last 12 months?',
    'Have we seen dissolution failures in tablet compression before?',
    'What is the procedure for handling a temperature excursion?',
    'Show me all deviations for Product Line B this year.',
    'If WHO walks in tomorrow, what are our top 5 risks?',
  ];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  async function handleSubmit(e) {
    e?.preventDefault();
    if (!input.trim() || isStreaming) return;

    const userMessage = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setIsStreaming(true);
    setCitations([]);

    setMessages((prev) => [...prev, { role: 'assistant', content: '', streaming: true }]);

    try {
      await streamQuery(
        userMessage,
        {},
        (token) => {
          setMessages((prev) => {
            const updated = [...prev];
            const last = updated[updated.length - 1];
            if (last.role === 'assistant') {
              last.content += token;
            }
            return [...updated];
          });
        },
        (citationData) => {
          setCitations(citationData);
        },
        (completeData) => {
          setMessages((prev) => {
            const updated = [...prev];
            const last = updated[updated.length - 1];
            if (last.role === 'assistant') {
              last.streaming = false;
              last.meta = completeData;
              last.citations = citations;
            }
            return [...updated];
          });
        }
      );
    } catch (err) {
      setMessages((prev) => {
        const updated = [...prev];
        const last = updated[updated.length - 1];
        if (last.role === 'assistant') {
          last.content = 'Error: Unable to reach the PharmaOps API. Please ensure all backend services (FastAPI, llama.cpp, OpenSearch, Ollama) are running.';
          last.streaming = false;
        }
        return [...updated];
      });
    } finally {
      setIsStreaming(false);
    }
  }

  function handleExampleClick(query) {
    setInput(query);
  }

  return (
    <div className="chat-layout">
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <div className="chat-messages">
          {messages.length === 0 && (
            <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 24 }}>
              <div style={{ textAlign: 'center' }}>
                <h2 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 8 }}>
                  Deviation Q&A
                </h2>
                <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', maxWidth: 500 }}>
                  Ask questions about deviations, SOPs, batch records, and audit findings. All answers are grounded in your indexed documents with citations.
                </p>
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, maxWidth: 700, justifyContent: 'center' }}>
                {exampleQueries.map((query, i) => (
                  <button
                    key={i}
                    onClick={() => handleExampleClick(query)}
                    style={{
                      padding: '8px 16px',
                      background: 'var(--bg-card)',
                      border: '1px solid var(--border-primary)',
                      borderRadius: 'var(--radius-md)',
                      color: 'var(--text-secondary)',
                      fontSize: '0.8rem',
                      cursor: 'pointer',
                      fontFamily: 'Inter, sans-serif',
                    }}
                  >
                    {query}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={`chat-message ${msg.role}`}>
              {msg.role === 'assistant' ? (
                <div>
                  <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.7 }}>
                    {msg.content}
                    {msg.streaming && <span className="typing-cursor" />}
                  </div>
                  {msg.meta && (
                    <div style={{ marginTop: 12, fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                      Model: {msg.meta.model_used} | Latency: {msg.meta.latency_ms}ms
                    </div>
                  )}
                </div>
              ) : (
                <span>{msg.content}</span>
              )}
            </div>
          ))}

          {citations.length > 0 && (
            <div className="citations-container">
              {citations.map((c, i) => (
                <span key={i} className="citation-chip">
                  {c.document_name} (p.{c.page_number || '?'})
                </span>
              ))}
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        <div className="chat-input-container">
          <form onSubmit={handleSubmit} className="chat-input-wrapper">
            <textarea
              className="chat-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSubmit();
                }
              }}
              placeholder="Ask about deviations, SOPs, batch records, or audit findings..."
              rows={1}
              disabled={isStreaming}
            />
            <button type="submit" className="btn btn-primary" disabled={isStreaming || !input.trim()}>
              {isStreaming ? 'Generating...' : 'Send'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
