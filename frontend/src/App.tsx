import { useState, useCallback } from 'react';
import UserProfile from './components/UserProfile';
import ChatInterface from './components/ChatInterface';
import MemoryList from './components/MemoryList';
import ConversationHistory from './components/ConversationHistory';
import MemoryNotification from './components/MemoryNotification';
import './App.css';

function App() {
  const [userId, setUserId] = useState<string | null>(null);
  const [memoryRefreshTrigger, setMemoryRefreshTrigger] = useState(0);

  const handleUserChange = useCallback((newUserId: string) => {
    setUserId(newUserId);
    // Reset memory refresh trigger when user changes
    setMemoryRefreshTrigger(0);
  }, []);

  const handleMemoryUpdate = useCallback(() => {
    // Trigger memory list refresh
    setMemoryRefreshTrigger((prev) => prev + 1);
  }, []);

  return (
    <div className="app">
      <MemoryNotification userId={userId || ''} onMemoryUpdate={handleMemoryUpdate} />
      
      <div className="app-header">
        <h1>小拾 (Shiy)</h1>
        <p className="subtitle">记忆拾荒者</p>
      </div>

      <div className="app-content">
        <div className="app-sidebar">
          <UserProfile userId={userId} onUserChange={handleUserChange} />
          <MemoryList userId={userId || ''} refreshTrigger={memoryRefreshTrigger} />
        </div>

        <div className="app-main">
          <div className="app-chat-section">
            {userId ? (
              <ChatInterface userId={userId} onMemoryUpdate={handleMemoryUpdate} />
            ) : (
              <div className="no-user-message">
                <p>请先创建或选择用户开始对话</p>
              </div>
            )}
          </div>
          <div className="app-history-section">
            {userId ? (
              <ConversationHistory userId={userId} />
            ) : (
              <div className="no-user-message">
                <p>对话历史将显示在这里</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;


