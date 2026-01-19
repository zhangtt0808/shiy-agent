# 小拾 (Shiy)

**Slogan**：捡拾你的记忆，归档成光。

一个基于 FastAPI + React 的智能记忆管理系统，能够从对话中自动提取、存储和检索用户的长期记忆。

## ✨ 功能特性

- 💬 **智能对话**：基于 LLM 的流式对话体验
- 🧠 **记忆管理**：自动从对话中提取重要记忆（事实、偏好、事件）
- 🔍 **语义搜索**：基于向量嵌入的智能记忆检索
- 📜 **对话历史**：完整的对话记录查看和管理
- 🔔 **实时通知**：通过 SSE 实时推送记忆更新
- 🐳 **Docker 支持**：完整的容器化部署方案

## 🏗️ 技术栈

### 后端
- **FastAPI**：异步 Python Web 框架
- **SQLAlchemy 2.0 Async**：异步 ORM
- **PostgreSQL + pgvector**：向量数据库
- **OpenAI/SiliconFlow**：LLM 和嵌入模型

### 前端
- **React 18 + TypeScript**：现代化前端框架
- **Vite**：快速构建工具
- **Axios**：HTTP 客户端
- **Nginx**：生产环境 Web 服务器

## 🚀 快速开始

### 前置要求

- Python 3.13+
- Node.js 20+
- Docker & Docker Compose（推荐）
- PostgreSQL（或使用 Docker）

### 使用 Docker Compose（推荐）

```bash
# 1. 克隆项目
git clone https://github.com/YOUR_USERNAME/shiy.git
cd shiy

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入你的 API 密钥

# 3. 启动所有服务
docker-compose up -d

# 4. 访问应用
# 前端：http://localhost:3000
# 后端 API：http://localhost:8000
# API 文档：http://localhost:8000/docs
```

### 手动安装

#### 后端

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 3. 启动数据库（使用 Docker）
docker-compose up -d db

# 4. 启动后端
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端

```bash
# 1. 进入前端目录
cd frontend

# 2. 安装依赖
npm install

# 3. 启动开发服务器
npm run dev
```

## 📁 项目结构

```
shiy/
├── app/                    # 后端应用
│   ├── api/               # API 路由
│   ├── core/              # 核心配置（LLM、日志、事件）
│   ├── crud/              # 数据库操作
│   ├── db/                # 数据库会话
│   ├── models/            # 数据模型
│   └── services/          # 业务逻辑
├── frontend/              # 前端应用
│   ├── src/
│   │   ├── api/          # API 客户端
│   │   ├── components/   # React 组件
│   │   └── types/        # TypeScript 类型
│   └── Dockerfile        # 前端 Docker 配置
├── scripts/              # 工具脚本
├── docker-compose.yaml   # 开发环境配置
├── docker-compose.prod.yaml  # 生产环境配置
└── Dockerfile            # 后端 Docker 配置
```

## 🔧 配置说明

### 环境变量

创建 `.env` 文件（参考 `.env.example`）：

```env
# 数据库
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/shiy_db

# LLM 配置
OPENAI_API_KEY=your_api_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# 嵌入模型配置
EMBEDDING_API_KEY=your_api_key
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536
```

## 📚 文档

- [快速启动指南](README_START.md)
- [部署文档](DEPLOYMENT.md)
- [GitHub 上传指南](GITHUB_SETUP.md)
- [前端 Docker 说明](frontend/README_DOCKER.md)

## 🐳 Docker 部署

### 开发环境

```bash
docker-compose up -d
```

### 生产环境

```bash
docker-compose -f docker-compose.prod.yaml up -d
```

## 🧪 API 文档

启动后端后，访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

[添加你的许可证]

## 🙏 致谢

感谢所有开源项目的贡献者。

---

**小拾 (Shiy)** - 让每一段对话都成为珍贵的记忆 ✨
