import { useEffect, useState } from 'react';
import { apiClient } from '../api/client';
import type { MemoryUpdateEvent } from '../types';
import './MemoryNotification.css';

interface MemoryNotificationProps {
  userId: string;
  onMemoryUpdate?: () => void;
}

export default function MemoryNotification({ userId, onMemoryUpdate }: MemoryNotificationProps) {
  const [notification, setNotification] = useState<string | null>(null);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    if (!userId) return;

    const eventSource = apiClient.createMemoryEventSource(userId);

    eventSource.addEventListener('connected', () => {
      console.log('SSE connected for user:', userId);
    });

    eventSource.addEventListener('memory_updated', (event: MessageEvent) => {
      try {
        const data: MemoryUpdateEvent = JSON.parse(event.data);
        console.log('Memory updated:', data);
        setNotification(`小拾捡到了新的记忆！当前共有 ${data.count} 条记忆。`);
        setIsVisible(true);

        // Auto-hide after 5 seconds
        setTimeout(() => {
          setIsVisible(false);
          setTimeout(() => setNotification(null), 300); // Wait for fade-out animation
        }, 5000);

        // Trigger memory list refresh
        if (onMemoryUpdate) {
          setTimeout(() => onMemoryUpdate(), 500);
        }
      } catch (error) {
        console.error('Failed to parse memory update event:', error);
      }
    });

    eventSource.addEventListener('error', (event) => {
      console.error('SSE error:', event);
      // EventSource will automatically reconnect
    });

    return () => {
      eventSource.close();
    };
  }, [userId, onMemoryUpdate]);

  if (!notification) return null;

  return (
    <div className={`memory-notification ${isVisible ? 'visible' : ''}`}>
      <div className="notification-content">
        <span className="notification-icon">✨</span>
        <span className="notification-text">{notification}</span>
        <button
          className="notification-close"
          onClick={() => {
            setIsVisible(false);
            setTimeout(() => setNotification(null), 300);
          }}
        >
          ×
        </button>
      </div>
    </div>
  );
}


