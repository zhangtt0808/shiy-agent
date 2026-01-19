import { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import type { User } from '../types';
import './UserProfile.css';

interface UserProfileProps {
  userId: string | null;
  onUserChange: (userId: string) => void;
}

export default function UserProfile({ userId, onUserChange }: UserProfileProps) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newUsername, setNewUsername] = useState('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (userId) {
      loadUser();
    } else {
      setUser(null);
    }
  }, [userId]);

  const loadUser = async () => {
    if (!userId) return;

    setLoading(true);
    setError(null);
    try {
      const userData = await apiClient.getUser(userId);
      setUser(userData);
    } catch (err: any) {
      console.error('Failed to load user:', err);
      setError('加载用户信息失败');
      if (err.response?.status === 404) {
        setUser(null);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleCreateUser = async () => {
    if (!newUsername.trim()) {
      setError('请输入用户名');
      return;
    }

    setCreating(true);
    setError(null);
    try {
      const newUser = await apiClient.createUser(null, newUsername.trim());
      setUser(newUser);
      setNewUsername('');
      onUserChange(newUser.id);
    } catch (err: any) {
      console.error('Failed to create user:', err);
      // Extract error message from axios error response
      let errorMessage = '创建用户失败';
      if (err.response) {
        const detail = err.response.data?.detail;
        if (typeof detail === 'string') {
          errorMessage = detail;
        } else if (detail && typeof detail === 'object') {
          errorMessage = detail.message || JSON.stringify(detail);
        } else {
          errorMessage = `请求失败: ${err.response.status} ${err.response.statusText}`;
        }
      } else if (err.message) {
        errorMessage = err.message;
      }
      setError(errorMessage);
    } finally {
      setCreating(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      handleCreateUser();
    }
  };

  return (
    <div className="user-profile">
      <h3>用户信息</h3>

      {loading ? (
        <div className="loading">加载中...</div>
      ) : user ? (
        <div className="user-info">
          <div className="user-field">
            <label>用户 ID</label>
            <div className="user-value user-id">{user.id}</div>
          </div>
          <div className="user-field">
            <label>用户名</label>
            <div className="user-value">{user.username}</div>
          </div>
          <div className="user-field">
            <label>创建时间</label>
            <div className="user-value">
              {new Date(user.created_at).toLocaleString('zh-CN')}
            </div>
          </div>
          <button className="refresh-button" onClick={loadUser}>
            刷新
          </button>
        </div>
      ) : (
        <div className="create-user">
          <p className="create-user-hint">请先创建或选择用户</p>
          <div className="create-user-form">
            <input
              type="text"
              className="username-input"
              value={newUsername}
              onChange={(e) => setNewUsername(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="输入用户名"
              disabled={creating}
            />
            <button
              className="create-button"
              onClick={handleCreateUser}
              disabled={creating || !newUsername.trim()}
            >
              {creating ? '创建中...' : '创建用户'}
            </button>
          </div>
          {error && <div className="error-message">{error}</div>}
        </div>
      )}

      {error && user && <div className="error-message">{error}</div>}
    </div>
  );
}


