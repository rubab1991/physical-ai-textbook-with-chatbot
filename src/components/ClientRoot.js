import React from 'react';
import { TranslationProvider } from '../contexts/TranslationContext';
import { ChatbotProvider } from '../contexts/ChatbotContext';

// Client-only root component to wrap the app with providers
const ClientRoot = ({ children }) => {
  console.log("ClientRoot component rendered!");
  return (
    <TranslationProvider>
      <ChatbotProvider>
        {children}
      </ChatbotProvider>
    </TranslationProvider>
  );
};

export default ClientRoot;