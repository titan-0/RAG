import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import { Upload, Send, Trash2, FileText, Loader2, X } from 'lucide-react';
import './App.css';

const API_BASE_URL = '/api';

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [pdfInfo, setPdfInfo] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState(null);
  const fileInputRef = useRef(null);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please upload a PDF file');
      return;
    }

    setIsUploading(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${API_BASE_URL}/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      setSessionId(response.data.session_id);
      setPdfInfo({
        filename: response.data.filename,
        pageCount: response.data.page_count,
        chunkCount: response.data.chunk_count,
      });
      setMessages([
        {
          type: 'system',
          content: `📄 ${response.data.filename} uploaded successfully! (${response.data.page_count} pages, ${response.data.chunk_count} chunks processed)`,
        },
      ]);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload PDF');
    } finally {
      setIsUploading(false);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!inputMessage.trim() || !sessionId || isLoading) return;

    const userMessage = inputMessage.trim();
    setInputMessage('');
    setMessages((prev) => [...prev, { type: 'user', content: userMessage }]);
    setIsLoading(true);
    setError(null);

    try {
      const response = await axios.post(`${API_BASE_URL}/ask`, {
        session_id: sessionId,
        question: userMessage,
      });

      setMessages((prev) => [
        ...prev,
        {
          type: 'assistant',
          content: response.data.answer,
          sources: response.data.sources,
        },
      ]);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to get answer');
      setMessages((prev) => [
        ...prev,
        {
          type: 'error',
          content: 'Sorry, I encountered an error processing your question.',
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewChat = async () => {
    if (sessionId) {
      try {
        await axios.delete(`${API_BASE_URL}/session/${sessionId}`);
      } catch (err) {
        console.error('Failed to delete session:', err);
      }
    }
    setSessionId(null);
    setPdfInfo(null);
    setMessages([]);
    setInputMessage('');
    setError(null);
  };

  return (
    <div className="app-container">
      {/* Sidebar */}
      <div className="sidebar">
        <div className="sidebar-header">
          <h2>📚 PDF Chat</h2>
          <p className="powered-by">Powered by Gemini</p>
        </div>

        <div className="sidebar-content">
          {pdfInfo && (
            <div className="pdf-info">
              <div className="pdf-info-header">
                <FileText size={20} />
                <span>Current Document</span>
              </div>
              <div className="pdf-details">
                <p className="pdf-filename">{pdfInfo.filename}</p>
                <p className="pdf-stats">
                  {pdfInfo.pageCount} pages · {pdfInfo.chunkCount} chunks
                </p>
              </div>
            </div>
          )}

          <button className="new-chat-btn" onClick={handleNewChat}>
            <X size={18} />
            New Chat
          </button>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="main-content">
        <div className="chat-container">
          {/* Welcome Screen */}
          {!sessionId && (
            <div className="welcome-screen">
              <div className="welcome-content">
                <h1>PDF Question Answering</h1>
                <p>Upload a PDF document and ask questions powered by Google Gemini AI</p>
                
                <div className="upload-area">
                  <input
                    type="file"
                    ref={fileInputRef}
                    onChange={handleFileUpload}
                    accept=".pdf"
                    style={{ display: 'none' }}
                  />
                  <button
                    className="upload-btn"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={isUploading}
                  >
                    {isUploading ? (
                      <>
                        <Loader2 size={20} className="spinning" />
                        Processing...
                      </>
                    ) : (
                      <>
                        <Upload size={20} />
                        Upload PDF
                      </>
                    )}
                  </button>
                </div>

                <div className="features">
                  <div className="feature">
                    <div className="feature-icon">🔍</div>
                    <h3>Intelligent Search</h3>
                    <p>AI-powered semantic search with Pinecone vector database</p>
                  </div>
                  <div className="feature">
                    <div className="feature-icon">💬</div>
                    <h3>Natural Conversation</h3>
                    <p>Ask questions in natural language using Gemini AI</p>
                  </div>
                  <div className="feature">
                    <div className="feature-icon">📌</div>
                    <h3>Source Citations</h3>
                    <p>Get answers with relevant excerpts from your document</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Messages */}
          {sessionId && (
            <div className="messages-container">
              {messages.map((message, index) => (
                <div key={index} className={`message message-${message.type}`}>
                  {message.type === 'system' && (
                    <div className="system-message">{message.content}</div>
                  )}
                  
                  {message.type === 'user' && (
                    <div className="user-message">
                      <div className="message-avatar">You</div>
                      <div className="message-content">{message.content}</div>
                    </div>
                  )}
                  
                  {message.type === 'assistant' && (
                    <div className="assistant-message">
                      <div className="message-avatar">AI</div>
                      <div className="message-content">
                        <div className="answer">{message.content}</div>
                        {message.sources && message.sources.length > 0 && (
                          <div className="sources">
                            <div className="sources-header">📎 Sources:</div>
                            {message.sources.map((source, idx) => (
                              <div key={idx} className="source-item">
                                <div className="source-meta">
                                  <span className="source-chunk">Chunk {source.chunk_index + 1}</span>
                                  <span className="source-score">Score: {(source.score * 100).toFixed(1)}%</span>
                                </div>
                                <span className="source-content">{source.content}</span>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {message.type === 'error' && (
                    <div className="error-message">{message.content}</div>
                  )}
                </div>
              ))}
              
              {isLoading && (
                <div className="message message-assistant">
                  <div className="assistant-message">
                    <div className="message-avatar">AI</div>
                    <div className="message-content">
                      <div className="typing-indicator">
                        <span></span>
                        <span></span>
                        <span></span>
                      </div>
                    </div>
                  </div>
                </div>
              )}
              
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Input Area */}
        {sessionId && (
          <div className="input-container">
            {error && (
              <div className="error-banner">
                ⚠️ {error}
              </div>
            )}
            
            <form onSubmit={handleSendMessage} className="input-form">
              <input
                type="text"
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                placeholder="Ask a question about your PDF..."
                className="message-input"
                disabled={isLoading}
              />
              <button
                type="submit"
                className="send-btn"
                disabled={!inputMessage.trim() || isLoading}
              >
                <Send size={20} />
              </button>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
