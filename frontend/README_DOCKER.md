# 前端 Docker 部署说明

## 构建和运行

### 开发环境（使用 docker-compose.yaml）

```bash
# 构建并启动所有服务（数据库、后端、前端）
docker-compose up -d

# 查看日志
docker-compose logs -f frontend

# 停止服务
docker-compose down
```

前端将在 `http://localhost:3000` 访问。

### 生产环境（使用 docker-compose.prod.yaml）

```bash
# 使用生产配置
docker-compose -f docker-compose.prod.yaml up -d

# 查看日志
docker-compose -f docker-compose.prod.yaml logs -f frontend
```

## 单独构建前端镜像

```bash
cd frontend
docker build -t shiy-frontend:latest .
docker run -p 3000:80 shiy-frontend:latest
```

## 架构说明

前端使用 **Nginx** 作为 Web 服务器，提供以下功能：

1. **静态文件服务**：提供 React 构建的静态文件
2. **API 代理**：将 `/api/*` 请求代理到后端服务（`shiy_app:8000`）
3. **SSE 支持**：支持 Server-Sent Events 用于实时通知
4. **Gzip 压缩**：自动压缩响应以提升性能
5. **缓存策略**：静态资源缓存 1 年，HTML 不缓存

## 环境变量

前端在构建时使用环境变量：

- `VITE_API_BASE_URL`：API 基础 URL（生产环境通常留空，使用相对路径）

在 Docker 环境中，nginx 会自动代理 `/api` 请求到后端，所以通常不需要设置此变量。

## 故障排查

### 前端无法连接后端

1. 检查后端服务是否运行：
   ```bash
   docker-compose ps
   ```

2. 检查网络连接：
   ```bash
   docker-compose exec frontend wget -O- http://shiy_app:8000/
   ```

3. 查看 nginx 日志：
   ```bash
   docker-compose logs frontend
   ```

### 静态文件 404

确保构建成功：
```bash
docker-compose build frontend
```

### SSE 连接失败

检查 nginx 配置中的 SSE 代理设置，确保 `proxy_buffering` 设置为 `off`。

## 自定义配置

修改 `frontend/nginx.conf` 可以自定义 nginx 配置，然后重新构建镜像。

