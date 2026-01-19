# 小拾 (Shiy) 前端

React + TypeScript + Vite 构建的前端应用，实现与小拾后端的完整交互。

## 功能特性

- 💬 **流式聊天**：实时显示小拾的回复
- 🧠 **记忆管理**：查看、过滤、删除记忆
- 📜 **对话历史**：查看历史对话记录
- 👤 **用户管理**：创建和管理用户
- 🔔 **实时通知**：通过 SSE 接收记忆更新提醒

## 快速开始

### 安装依赖

```bash
cd frontend
npm install
```

### 配置环境变量

创建 `.env` 文件（参考 `.env.example`）：

```env
VITE_API_BASE_URL=http://localhost:8000
```

### 启动开发服务器

```bash
npm run dev
```

前端将在 `http://localhost:3000` 启动（或 Vite 分配的端口）。

### 构建生产版本

```bash
npm run build
```

构建产物在 `dist/` 目录。

## 项目结构

```
frontend/
├── src/
│   ├── api/           # API 客户端
│   ├── components/     # React 组件
│   ├── types/         # TypeScript 类型定义
│   ├── App.tsx        # 主应用组件
│   └── main.tsx       # 应用入口
├── package.json
├── vite.config.ts
└── tsconfig.json
```

## 使用说明

1. **创建用户**：在左侧用户信息区域创建新用户
2. **开始对话**：在中间聊天区域输入消息并发送
3. **查看记忆**：左侧记忆列表会显示用户的记忆，支持按类型和重要性过滤
4. **查看历史**：底部对话历史区域显示所有历史对话
5. **记忆更新提醒**：当小拾提取到新记忆时，右上角会显示通知

## 技术栈

- **React 18**：UI 框架
- **TypeScript**：类型安全
- **Vite**：构建工具
- **Axios**：HTTP 客户端
- **CSS3**：样式（无框架依赖）


