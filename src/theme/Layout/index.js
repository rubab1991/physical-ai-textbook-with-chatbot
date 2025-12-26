import React from 'react';
import BrowserOnly from '@docusaurus/BrowserOnly';
import OriginalLayout from '@theme-original/Layout';
import Chatbot from '@site/src/components/Chatbot/Chatbot';

export default function Layout(props) {
  return (
    <>
      <OriginalLayout {...props} />
      <BrowserOnly>
        {() => <Chatbot />}
      </BrowserOnly>
    </>
  );
}