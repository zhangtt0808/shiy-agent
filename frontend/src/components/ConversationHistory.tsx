import { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import type { Conversation } from '../types';
import './ConversationHistory.css';

interface ConversationHistoryProps {
  userId: string;
}

export default function ConversationHistory({ userId }: ConversationHistoryProps) {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [selectedDetail, setSelectedDetail] = useState<Conversation | null>(null);

  const loadConversations = async () => {
    if (!userId) return;

    setLoading(true);
    try {
      const response = await apiClient.getConversations(userId, {
        limit: 50,
        offset: 0,
      });
      setConversations(response.items);
    } catch (error) {
      console.error('Failed to load conversations:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadConversations();
  }, [userId]);

  const handleSelect = async (conversationId: number) => {
    if (selectedId === conversationId) {
      setSelectedId(null);
      setSelectedDetail(null);
      return;
    }

    setSelectedId(conversationId);
    try {
      const detail = await apiClient.getConversationDetail(userId, conversationId);
      setSelectedDetail(detail);
    } catch (error) {
      console.error('Failed to load conversation detail:', error);
    }
  };

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));

    if (days === 0) {
      return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    } else if (days === 1) {
      return '昨天 ' + date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    } else if (days < 7) {
      return `${days}天前`;
    } else {
      return date.toLocaleDateString('zh-CN');
    }
  };

  // Group conversations by date
  const groupedConversations = conversations.reduce((acc, conv) => {
    const date = new Date(conv.created_at).toLocaleDateString('zh-CN');
    if (!acc[date]) {
      acc[date] = [];
    }
    acc[date].push(conv);
    return acc;
  }, {} as Record<string, Conversation[]>);

  return (
    <div className="conversation-history">
      <div className="conversation-header">
        <h3>对话历史</h3>
        <button className="refresh-button" onClick={loadConversations} disabled={loading}>
          {loading ? '加载中...' : '刷新'}
        </button>
      </div>

      <div className="conversation-list">
        {loading && conversations.length === 0 ? (
          <div className="loading">加载中...</div>
        ) : conversations.length === 0 ? (
          <div className="empty-state">暂无对话记录</div>
        ) : (
          Object.entries(groupedConversations).map(([date, convs]) => (
            <div key={date} className="conversation-group">
              <div className="conversation-date">{date}</div>
              {convs.map((conv) => (
                <div
                  key={conv.id}
                  className={`conversation-item ${selectedId === conv.id ? 'selected' : ''}`}
                  onClick={() => handleSelect(conv.id)}
                >
                  <div className="conversation-preview">
                    <span className={`conversation-role role-${conv.role}`}>
                      {conv.role === 'user' ? '你' : '小拾'}
                    </span>
                    <span className="conversation-time">{formatTime(conv.created_at)}</span>
                  </div>
                  <div className="conversation-content-preview">
                    {conv.content.length > 50 ? conv.content.substring(0, 50) + '...' : conv.content}
                  </div>
                </div>
              ))}
            </div>
          ))
        )}
      </div>

      {selectedDetail && (
        <div className="conversation-detail">
          <div className="detail-header">
            <h4>对话详情</h4>
            <button className="close-button" onClick={() => setSelectedId(null)}>
              ×
            </button>
          </div>
          <div className="detail-content">
            <div className={`detail-message message-${selectedDetail.role}`}>
              <div className="message-role">
                {selectedDetail.role === 'user' ? '你' : '小拾'}
              </div>
              <div className="message-text">{selectedDetail.content}</div>
              <div className="message-time">
                {new Date(selectedDetail.created_at).toLocaleString('zh-CN')}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}


