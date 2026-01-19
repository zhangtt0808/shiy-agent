import { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import type { Memory } from '../types';
import './MemoryList.css';

interface MemoryListProps {
  userId: string;
  refreshTrigger?: number;
}

export default function MemoryList({ userId, refreshTrigger }: MemoryListProps) {
  const [memories, setMemories] = useState<Memory[]>([]);
  const [loading, setLoading] = useState(false);
  const [filterType, setFilterType] = useState<string>('');
  const [minImportance, setMinImportance] = useState<number>(0);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const loadMemories = async () => {
    if (!userId) return;

    setLoading(true);
    try {
      const response = await apiClient.getMemories(userId, {
        limit: 100,
        offset: 0,
        memory_type: filterType || undefined,
        min_importance: minImportance > 0 ? minImportance : undefined,
      });
      setMemories(response.items);
    } catch (error) {
      console.error('Failed to load memories:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMemories();
  }, [userId, filterType, minImportance, refreshTrigger]);

  const handleDelete = async (memoryId: number) => {
    if (!confirm('确定要删除这条记忆吗？')) return;

    setDeletingId(memoryId);
    try {
      await apiClient.deleteMemory(memoryId, userId);
      await loadMemories();
    } catch (error) {
      console.error('Failed to delete memory:', error);
      alert('删除失败，请稍后再试');
    } finally {
      setDeletingId(null);
    }
  };

  const getTypeLabel = (type: string) => {
    const labels: Record<string, string> = {
      fact: '事实',
      preference: '偏好',
      event: '事件',
    };
    return labels[type] || type;
  };

  const getTypeColor = (type: string) => {
    const colors: Record<string, string> = {
      fact: '#007bff',
      preference: '#28a745',
      event: '#ffc107',
    };
    return colors[type] || '#6c757d';
  };

  const renderStars = (importance: number) => {
    return '★'.repeat(importance) + '☆'.repeat(10 - importance);
  };

  return (
    <div className="memory-list">
      <div className="memory-list-header">
        <h3>记忆库</h3>
        <button className="refresh-button" onClick={loadMemories} disabled={loading}>
          {loading ? '加载中...' : '刷新'}
        </button>
      </div>

      <div className="memory-filters">
        <select
          className="filter-select"
          value={filterType}
          onChange={(e) => setFilterType(e.target.value)}
        >
          <option value="">全部类型</option>
          <option value="fact">事实</option>
          <option value="preference">偏好</option>
          <option value="event">事件</option>
        </select>

        <select
          className="filter-select"
          value={minImportance}
          onChange={(e) => setMinImportance(Number(e.target.value))}
        >
          <option value="0">全部重要性</option>
          <option value="5">5星以上</option>
          <option value="7">7星以上</option>
          <option value="9">9星以上</option>
        </select>
      </div>

      <div className="memory-items">
        {loading && memories.length === 0 ? (
          <div className="loading">加载中...</div>
        ) : memories.length === 0 ? (
          <div className="empty-state">暂无记忆</div>
        ) : (
          memories.map((memory) => (
            <div key={memory.id} className="memory-item">
              <div className="memory-header">
                <span
                  className="memory-type-badge"
                  style={{ backgroundColor: getTypeColor(memory.memory_type) }}
                >
                  {getTypeLabel(memory.memory_type)}
                </span>
                <div className="memory-importance">
                  <span className="stars">{renderStars(memory.importance)}</span>
                  <span className="importance-value">{memory.importance}/10</span>
                </div>
              </div>
              <div className="memory-content">{memory.content}</div>
              <div className="memory-footer">
                <span className="memory-time">
                  {new Date(memory.created_at).toLocaleString('zh-CN')}
                </span>
                <button
                  className="delete-button"
                  onClick={() => handleDelete(memory.id)}
                  disabled={deletingId === memory.id}
                >
                  {deletingId === memory.id ? '删除中...' : '删除'}
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}


