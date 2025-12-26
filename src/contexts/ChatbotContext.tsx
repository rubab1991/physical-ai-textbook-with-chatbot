import React, { createContext, useContext, useState, ReactNode } from 'react';
import Chatbot from '../components/Chatbot/Chatbot';

interface ChatbotContextType {
  isChatbotOpen: boolean;
  toggleChatbot: () => void;
}

const ChatbotContext = createContext<ChatbotContextType | undefined>(undefined);

export const ChatbotProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [isChatbotOpen, setIsChatbotOpen] = useState(false);

  const toggleChatbot = () => {
    setIsChatbotOpen(!isChatbotOpen);
  };

  return (
    <ChatbotContext.Provider value={{ isChatbotOpen, toggleChatbot }}>
      {children}
      <Chatbot />
    </ChatbotContext.Provider>
  );
};

export const useChatbot = () => {
  const context = useContext(ChatbotContext);
  if (context === undefined) {
    throw new Error('useChatbot must be used within a ChatbotProvider');
  }
  return context;
};