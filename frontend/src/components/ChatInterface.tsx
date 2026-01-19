import { useState, useRef, useEffect } from 'react';
import { apiClient } from '../api/client';
import type { ChatRequest } from '../types';
import './ChatInterface.css';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

interface ChatInterfaceProps {
  userId: string;
  onMemoryUpdate?: () => void;
}

export default function ChatInterface({ userId, onMemoryUpdate }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [currentResponse, setCurrentResponse] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, currentResponse]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');
    setIsLoading(true);
    setCurrentResponse('');

    // Add user message
    const newUserMessage: Message = {
      role: 'user',
      content: userMessage,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, newUserMessage]);

    try {
      const request: ChatRequest = {
        user_id: userId,
        message: userMessage,
      };

      let fullResponse = '';
      try {
        await apiClient.streamChat(
          request,
          (chunk) => {
            fullResponse += chunk;
            setCurrentResponse(fullResponse);
          },
          (error) => {
            console.error('Chat error:', error);
            fullResponse += '\n（小拾暂时捡不到合适的回应了，我们稍后再试。）';
            setCurrentResponse(fullResponse);
          }
        );
      } catch (error) {
        console.error('Stream error:', error);
        fullResponse += '\n（发送消息时出错了，请稍后再试。）';
        setCurrentResponse(fullResponse);
      }

      // Add assistant response when complete
      if (fullResponse) {
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: fullResponse,
            timestamp: new Date(),
          },
        ]);
        setCurrentResponse('');
        if (onMemoryUpdate) {
          // Trigger memory list refresh after a short delay
          setTimeout(() => onMemoryUpdate(), 1000);
        }
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: '（发送消息时出错了，请稍后再试。）',
          timestamp: new Date(),
        },
      ]);
      setCurrentResponse('');
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="chat-interface">
      <div className="chat-messages">
        {messages.map((msg, idx) => (
          <div key={idx} className={`message message-${msg.role}`}>
            <div className="message-content">{msg.content}</div>
            <div className="message-time">
              {msg.timestamp.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}
            </div>
          </div>
        ))}
        {currentResponse && (
          <div className="message message-assistant">
            <div className="message-content">
              {currentResponse}
              <span className="typing-cursor">▋</span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-container">
        <textarea
          ref={inputRef}
          className="chat-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="输入消息..."
          rows={3}
          disabled={isLoading}
        />
        <button className="send-button" onClick={handleSend} disabled={isLoading || !input.trim()}>
          {isLoading ? '发送中...' : '发送'}
        </button>
      </div>
    </div>
  );
}

