# 小拾 (Shiy) 启动指南

## 快速启动

### 1. 启动后端

确保 PostgreSQL 数据库正在运行（通过 Docker Compose）：

```bash
docker-compose up -d db
```

然后启动 FastAPI 后端：

```bash
# 激活虚拟环境（如果使用）
# source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate      # Windows

# 安装依赖（如果还没安装）
pip install -r requirements.txt

# 启动后端服务器
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端将在 `http://localhost:8000` 启动。

### 2. 启动前端

打开新的终端窗口，进入前端目录：

```bash
cd frontend

# 安装依赖（如果还没安装）
npm install

# 启动开发服务器
npm run dev
```

前端将在 `http://localhost:3000` 或 `http://localhost:5173` 启动（取决于 Vite 配置）。

### 3. 访问应用

在浏览器中打开前端地址（通常是 `http://localhost:3000`）。

## 验证后端是否运行

访问 `http://localhost:8000/` 应该看到：

```json
{
  "project": "小拾 (Shiy)",
  "version": "0.1.0",
  "status": "online"
}
```

访问 `http://localhost:8000/docs` 可以查看 API 文档（Swagger UI）。

## 常见问题

### 后端无法启动

1. **数据库连接失败**：
   - 确保 PostgreSQL 容器正在运行：`docker-compose ps`
   - 检查 `.env` 文件中的 `DATABASE_URL` 配置

2. **端口被占用**：
   - 修改 `uvicorn` 命令中的 `--port` 参数
   - 或停止占用 8000 端口的其他服务

### 前端无法连接后端

1. **检查后端是否运行**：
   - 访问 `http://localhost:8000/` 确认后端在线

2. **检查 CORS 配置**：
   - 确保 `app/main.py` 中的 CORS 配置包含前端端口
   - 默认支持 `http://localhost:3000` 和 `http://localhost:5173`

3. **检查 API 基础 URL**：
   - 确认 `frontend/.env` 中的 `VITE_API_BASE_URL` 设置正确
   - 或检查 `frontend/src/api/client.ts` 中的默认值

### 网络错误

如果前端显示"网络错误"：

1. 确认后端正在运行（访问 `http://localhost:8000/`）
2. 检查浏览器控制台（F12）查看具体错误
3. 检查后端日志查看是否有错误信息
4. 确认防火墙没有阻止连接

## 开发模式

后端使用 `--reload` 参数会自动重载代码更改。

前端使用 Vite 的热模块替换（HMR），代码更改会自动刷新。

## 生产部署

参考 `DEPLOYMENT.md` 了解生产环境部署指南。

