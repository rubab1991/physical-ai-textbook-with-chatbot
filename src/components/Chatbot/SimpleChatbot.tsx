import React from 'react';
import { createPortal } from 'react-dom';

// A minimal version of the chatbot for testing
const SimpleChatbot = () => {
  React.useEffect(() => {
    console.log("SimpleChatbot component rendered!");

    // Create a container for the portal if it doesn't exist
    let debugContainer = document.getElementById('chatbot-debug-container');
    if (!debugContainer) {
      debugContainer = document.createElement('div');
      debugContainer.id = 'chatbot-debug-container';
      document.body.appendChild(debugContainer);
    }
  }, []);

  const debugBoxElement = (
    <div
      style={{
        position: 'fixed',
        top: '10px',
        left: '10px',
        backgroundColor: 'red',
        color: 'white',
        padding: '15px',
        zIndex: 2147483647, // Maximum possible z-index
        fontSize: '16px',
        fontWeight: 'bold',
        border: '4px solid #fff',
        boxShadow: '0 6px 25px rgba(0,0,0,0.7), 0 0 0 3px #dc3545, 0 0 30px #ff0000',
        borderRadius: '10px',
        minWidth: '220px',
        textAlign: 'center',
        pointerEvents: 'auto',
        fontFamily: 'Arial, sans-serif',
        textShadow: '1px 1px 2px rgba(0,0,0,0.5)'
      }}>
      CHATBOT MOUNTED - SIMPLE
    </div>
  );

  return (
    <>
      {/* Render debug box using portal to ensure it's always visible */}
      {typeof window !== 'undefined' && createPortal(debugBoxElement, document.getElementById('chatbot-debug-container') || document.body)}
    </>
  );
};

export default SimpleChatbot;