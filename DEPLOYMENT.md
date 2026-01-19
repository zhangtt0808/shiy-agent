# 小拾 (Shiy) 公有云部署指南

## 📋 部署前准备

### 1. 环境变量配置

创建 `.env.production` 文件（**不要提交到 Git**）：

```env
# 数据库配置（使用云服务商提供的托管 Postgres）
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/shiy_db

# LLM 配置
LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini

# Embedding 配置（如果使用硅基流动）
EMBEDDING_API_KEY=your_embedding_key
EMBEDDING_BASE_URL=https://api.siliconflow.cn/v1
EMBEDDING_MODEL=your_embedding_model
EMBEDDING_DIMENSIONS=1024

# 应用配置
PROJECT_NAME=小拾 (Shiy)
VERSION=0.1.0
PORT=8000

# Postgres 配置（如果使用 docker-compose）
POSTGRES_USER=shiy_admin
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=shiy_db
```

### 2. 安全注意事项

- ✅ **所有 API Key 必须通过环境变量配置**，不要硬编码
- ✅ **数据库密码使用强密码**（至少 16 位，包含大小写字母、数字、特殊字符）
- ✅ **生产环境禁用 `.env` 文件**，使用云服务商的环境变量管理
- ✅ **启用 HTTPS**（通过反向代理或云服务商的负载均衡器）
- ✅ **配置防火墙**，只开放必要端口

---

## 🚀 部署方案

### 方案 A：Docker Compose（适合 VPS/云服务器）

**适用场景**：阿里云 ECS、腾讯云 CVM、AWS EC2、Azure VM 等

#### 步骤：

1. **准备服务器**（推荐配置）：
   - CPU: 2 核+
   - 内存: 4GB+
   - 磁盘: 50GB+ SSD
   - 操作系统: Ubuntu 22.04 LTS / Debian 11+

2. **安装 Docker 和 Docker Compose**：
```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
sudo apt-get install docker-compose-plugin

# 验证安装
docker --version
docker compose version
```

3. **上传项目代码**：
```bash
# 使用 Git
git clone <your-repo-url>
cd shiy

# 或使用 SCP
scp -r ./shiy user@your-server:/opt/
```

4. **配置环境变量**：
```bash
# 在服务器上创建 .env.production
nano .env.production
# 填入所有必要的环境变量
```

5. **构建并启动**：
```bash
# 使用生产环境配置
docker compose -f docker-compose.prod.yaml --env-file .env up -d --build

# 查看日志
docker compose -f docker-compose.prod.yaml logs -f app
```

6. **配置 Nginx 反向代理**（可选，推荐）：
```nginx
# /etc/nginx/sites-available/shiy
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

7. **启用 HTTPS（Let's Encrypt）**：
```bash
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

### 方案 B：云服务商容器服务（推荐）

#### AWS ECS / Fargate

1. **推送镜像到 ECR**：
```bash
# 登录 ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

# 构建并推送
docker build -t shiy:latest .
docker tag shiy:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/shiy:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/shiy:latest
```

2. **创建 ECS 任务定义**：
   - 使用 AWS Console 或 Terraform
   - 配置环境变量（从 Secrets Manager 或 Parameter Store 读取）
   - 连接到 RDS Postgres（启用 pgvector 扩展）

3. **配置负载均衡器**：
   - Application Load Balancer (ALB)
   - 配置 HTTPS 证书（ACM）
   - 健康检查路径：`/`

#### 阿里云容器服务 ACK

1. **推送镜像到 ACR**：
```bash
docker login --username=<your-username> registry.cn-hangzhou.aliyuncs.com
docker tag shiy:latest registry.cn-hangzhou.aliyuncs.com/<namespace>/shiy:latest
docker push registry.cn-hangzhou.aliyuncs.com/<namespace>/shiy:latest
```

2. **创建 Kubernetes Deployment**：
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shiy-app
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: shiy
        image: registry.cn-hangzhou.aliyuncs.com/<namespace>/shiy:latest
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: shiy-secrets
              key: database-url
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: shiy-secrets
              key: openai-api-key
        ports:
        - containerPort: 8000
```

3. **配置 Ingress**（HTTPS + 域名）

#### 腾讯云 TKE

类似阿里云 ACK，使用腾讯云容器镜像服务 TCR。

---

### 方案 C：Serverless（适合小规模/测试）

#### Vercel / Railway / Render

1. **连接 GitHub 仓库**
2. **配置环境变量**（在平台 Dashboard）
3. **使用托管 Postgres**（Railway/Render 提供）
4. **自动部署**

**注意**：Serverless 平台可能不支持 WebSocket（流式响应），需要调整代码。

---

## 🗄️ 数据库部署

### 选项 1：托管数据库（推荐）

- **AWS RDS**：创建 Postgres 实例，手动启用 pgvector 扩展
- **阿里云 RDS PostgreSQL**：支持 pgvector
- **腾讯云 TencentDB for PostgreSQL**：支持 pgvector
- **Azure Database for PostgreSQL**：支持 pgvector

**启用 pgvector 扩展**：
```sql
-- 在 RDS 控制台执行 SQL
CREATE EXTENSION IF NOT EXISTS vector;
```

### 选项 2：自建数据库（Docker）

使用 `docker-compose.prod.yaml` 中的 `db` 服务，但需要：
- 配置数据卷持久化
- 定期备份
- 监控磁盘空间

---

## 🔒 安全加固

### 1. 环境变量管理

**AWS**：使用 Secrets Manager 或 Systems Manager Parameter Store
```python
# 示例：从 AWS Secrets Manager 读取
import boto3
secrets = boto3.client('secretsmanager')
response = secrets.get_secret_value(SecretId='shiy/production')
```

**阿里云**：使用密钥管理服务 KMS

### 2. 网络安全

- 数据库只允许应用服务器访问（安全组/防火墙规则）
- 应用服务器只开放 80/443 端口（通过负载均衡器）
- 使用 VPC 私有网络隔离

### 3. 日志和监控

- 配置日志收集（CloudWatch / 阿里云日志服务）
- 设置告警（CPU、内存、错误率）
- 定期检查日志中的敏感信息泄露

---

## 📊 性能优化

### 1. 应用层

- 使用 Gunicorn + Uvicorn Workers（如果不用 Docker）：
```bash
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

- 配置连接池大小（已在代码中优化）

### 2. 数据库层

- 使用连接池（已配置 `pool_size=5, max_overflow=10`）
- 定期执行 `VACUUM ANALYZE`
- 监控慢查询

### 3. 缓存（可选）

- Redis 缓存频繁查询的记忆
- CDN 缓存静态资源（如果有）

---

## 🔄 持续部署（CI/CD）

### GitHub Actions 示例

创建 `.github/workflows/deploy.yml`：

```yaml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Build Docker image
        run: docker build -t shiy:latest .
      
      - name: Push to registry
        run: |
          # 推送到你的容器镜像仓库
          docker push your-registry/shiy:latest
      
      - name: Deploy to server
        run: |
          # SSH 到服务器并更新容器
          ssh user@server "cd /opt/shiy && docker compose pull && docker compose up -d"
```

---

## ✅ 部署检查清单

- [ ] 环境变量已配置（所有 API Key、数据库 URL）
- [ ] 数据库已创建并启用 pgvector 扩展
- [ ] Docker 镜像已构建并推送
- [ ] 容器健康检查通过（`curl http://your-domain/`）
- [ ] HTTPS 已配置（SSL 证书）
- [ ] 防火墙规则已配置
- [ ] 日志收集已配置
- [ ] 监控告警已设置
- [ ] 备份策略已制定（数据库定期备份）
- [ ] 域名 DNS 已解析

---

## 🆘 故障排查

### 应用无法启动

1. 检查日志：`docker compose logs app`
2. 检查环境变量：确保所有必需变量已设置
3. 检查数据库连接：`DATABASE_URL` 是否正确

### 数据库连接失败

1. 检查数据库是否运行：`docker compose ps db`
2. 检查网络连接：`docker compose exec app ping db`
3. 检查数据库日志：`docker compose logs db`

### 向量搜索不工作

1. 确认 pgvector 扩展已启用：`SELECT * FROM pg_extension WHERE extname = 'vector';`
2. 检查 embedding 字段是否有数据：`SELECT COUNT(*) FROM memory_entries WHERE embedding IS NOT NULL;`
3. 检查 Embedding API 配置：`EMBEDDING_API_KEY` 和 `EMBEDDING_BASE_URL`

---

## 📞 支持

如有问题，请查看项目日志或联系维护团队。

---

## 🎯 快速部署命令（VPS/云服务器）

```bash
# 1. 克隆项目
git clone <your-repo-url>
cd shiy

# 2. 创建环境变量文件
cp .env.example .env.production
nano .env.production  # 填入所有配置

# 3. 启动服务
docker compose -f docker-compose.prod.yaml --env-file .env.production up -d --build

# 4. 查看日志
docker compose -f docker-compose.prod.yaml logs -f app

# 5. 检查健康状态
curl http://localhost:8000/
```

---

## 🔧 常用运维命令

```bash
# 查看服务状态
docker compose -f docker-compose.prod.yaml ps

# 重启应用
docker compose -f docker-compose.prod.yaml restart app

# 更新代码并重新部署
git pull
docker compose -f docker-compose.prod.yaml up -d --build app

# 查看数据库
docker compose -f docker-compose.prod.yaml exec db psql -U shiy_admin -d shiy_db

# 备份数据库
docker compose -f docker-compose.prod.yaml exec db pg_dump -U shiy_admin shiy_db > backup_$(date +%Y%m%d).sql

# 恢复数据库
docker compose -f docker-compose.prod.yaml exec -T db psql -U shiy_admin shiy_db < backup_20260119.sql
```

