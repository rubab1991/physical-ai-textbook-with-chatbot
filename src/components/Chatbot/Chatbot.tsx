import React, { useState, useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import styles from './chatbot.module.css';

interface Message {
  id: string;
  content: string;
  role: 'user' | 'assistant';
  timestamp: Date;
  sources?: Array<{
    chapter_id: string;
    relevance_score: number;
    content_preview: string;
  }>;
}

const Chatbot: React.FC = () => {
  const { siteConfig } = useDocusaurusContext();
  const chatbotBackendUrl = (siteConfig.customFields as any)?.REACT_APP_RAG_BACKEND_URL || 'https://rubab12345678-rag-chatbot.hf.space/';

  // Log backend URL once for debugging (safe, no secrets exposed)
  React.useEffect(() => {
    console.log("Chatbot backend URL configured:", chatbotBackendUrl);
  }, [chatbotBackendUrl]);

  // Log only once when the component mounts
  React.useEffect(() => {
    console.log("Chatbot mounted ONCE");
    // Reset session ID when component mounts to start a new session
    const newSessionId = 'session-' + Date.now().toString();
    sessionStorage.setItem('session_id', newSessionId);
  }, []);

  // Error logging for debugging
  React.useEffect(() => {
    const handleError = (e: ErrorEvent) => {
      console.error("JavaScript Error in Chatbot:", e.error);
      console.error("Error message:", e.message);
      console.error("Error stack:", e.error?.stack);
    };

    window.addEventListener('error', handleError);
    return () => window.removeEventListener('error', handleError);
  }, []);

  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      content: 'Hello! I\'m your Physical AI & Humanoid Robotics textbook assistant. Ask me anything about the content!',
      role: 'assistant',
      timestamp: new Date(),
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(true);
  const messagesEndRef = useRef<null | HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      content: inputValue,
      role: 'user',
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    try {
      // Generate a user ID and session ID for tracking
      // Store user ID in session storage to maintain consistency across sessions
      const userId = sessionStorage.getItem('user_id') || 'user-' + Date.now().toString();
      if (!sessionStorage.getItem('user_id')) {
        sessionStorage.setItem('user_id', userId);
      }

      // Generate a session ID for this chat session
      const sessionId = sessionStorage.getItem('session_id') || 'session-' + Date.now().toString();
      if (!sessionStorage.getItem('session_id')) {
        sessionStorage.setItem('session_id', sessionId);
      }

      console.log('Making request to:', `${chatbotBackendUrl}/api/chat`);
      console.log('Request body:', {
        message: inputValue,
        session_id: sessionId,
        user_id: userId
      });

      // Call the backend API
      const response = await fetch(`${chatbotBackendUrl}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: inputValue,
          session_id: sessionId,
          user_id: userId,
        }),
      });

      console.log('Response status:', response.status);
      console.log('Response ok:', response.ok);

      if (!response.ok) {
        const errorText = await response.text();
        console.error('API request failed with status:', response.status, 'and body:', errorText);
        // Try to parse error as JSON if possible
        let parsedError = errorText;
        try {
          const errorJson = JSON.parse(errorText);
          parsedError = errorJson.detail || errorJson.message || errorText;
        } catch (e) {
          // If not JSON, use the text as is
          parsedError = errorText;
        }

        // Create a more descriptive error message based on the status code
        let errorMessage = 'Sorry, I encountered an error processing your request. ';
        if (response.status === 404) {
          errorMessage += `The API endpoint was not found. Please check if the backend service is running and the URL is correct. Details: ${parsedError}`;
        } else if (response.status === 429) {
          errorMessage += 'Too many requests. Please wait a moment and try again.';
        } else if (response.status >= 500) {
          errorMessage += 'The server is experiencing issues. Please try again later.';
        } else {
          errorMessage += `Error: ${parsedError}`;
        }
        throw new Error(errorMessage);
      }

      const data = await response.json();
      console.log('Response data:', data);

      // Add assistant message
      const assistantMessage: Message = {
        id: Date.now().toString(),
        content: data.response,
        role: 'assistant',
        timestamp: new Date(),
        sources: data.sources || [],
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Error sending message:', error);

      const errorMessage: Message = {
        id: Date.now().toString(),
        content: error instanceof Error ? error.message : 'Sorry, I encountered an error processing your request. Please try again.',
        role: 'assistant',
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <div className={styles.chatbotContainer}>
        {/* Chatbot header with toggle button */}
        <div
          className={`${styles.chatbotHeader} ${isOpen ? styles.open : ''}`}
          onClick={() => setIsOpen(!isOpen)}
        >
          <div className={styles.headerContent}>
            <h3>Physical AI Assistant</h3>
            <div className={styles.toggleButton}>
              {isOpen ? '−' : '+'}
            </div>
          </div>
        </div>

      {/* Chatbot body */}
      {isOpen && (
        <div className={styles.chatbotBody}>
          <div className={styles.messagesContainer}>
            {messages.map((message) => (
              <div
                key={message.id}
                className={`${styles.message} ${styles[message.role]}`}
              >
                <div className={styles.messageContent}>
                  {message.content}
                </div>
                {message.sources && message.sources.length > 0 && (
                  <div className={styles.sources}>
                    <details className={styles.sourcesDetails}>
                      <summary>Sources</summary>
                      {message.sources.map((source, index) => (
                        <div key={index} className={styles.source}>
                          <strong>Chapter:</strong> {source.chapter_id}
                          <br />
                          <strong>Relevance:</strong> {(source.relevance_score * 100).toFixed(1)}%
                        </div>
                      ))}
                    </details>
                  </div>
                )}
              </div>
            ))}
            {isLoading && (
              <div className={`${styles.message} ${styles.assistant}`}>
                <div className={styles.typingIndicator}>
                  <div className={styles.dot}></div>
                  <div className={styles.dot}></div>
                  <div className={styles.dot}></div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form onSubmit={handleSendMessage} className={styles.inputContainer}>
            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder="Ask about Physical AI, ROS, simulation, etc..."
              className={styles.input}
              disabled={isLoading}
            />
            <button
              type="submit"
              className={styles.sendButton}
              disabled={isLoading || !inputValue.trim()}
            >
              Send
            </button>
          </form>
        </div>
      )}
    </div>
  </>
);
};

export default Chatbot;