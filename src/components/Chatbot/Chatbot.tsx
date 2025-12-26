import React, { useState, useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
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
  // Log only once when the component mounts
  React.useEffect(() => {
    console.log("Chatbot mounted ONCE");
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
      // Use hardcoded backend URL for Docusaurus compatibility
      // In production, this should match your backend deployment
      const backendUrl = 'http://localhost:8000';

      console.log('Making request to:', `${backendUrl}/api/chat`);
      console.log('Request body:', { message: inputValue, session_id: 'session-' + Date.now() });

      // Call the backend API
      const response = await fetch(`${backendUrl}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: inputValue,
          session_id: 'session-' + Date.now(),
        }),
      });

      console.log('Response status:', response.status);
      console.log('Response ok:', response.ok);

      if (!response.ok) {
        const errorText = await response.text();
        console.error('API request failed with status:', response.status, 'and body:', errorText);
        throw new Error(`API request failed with status ${response.status}: ${errorText}`);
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
        content: 'Sorry, I encountered an error processing your request. Please try again.',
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