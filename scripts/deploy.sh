#!/bin/bash
# Simple deployment script for Shiy (example)

set -e

echo "🚀 开始部署小拾 (Shiy)..."

# Check if .env.production exists
if [ ! -f .env.production ]; then
    echo "❌ 错误: .env.production 文件不存在"
    echo "请创建 .env.production 并配置所有必要的环境变量"
    exit 1
fi

# Build Docker image
echo "📦 构建 Docker 镜像..."
docker build -t shiy:latest .

# Stop existing containers
echo "🛑 停止现有容器..."
docker compose -f docker-compose.prod.yaml down || true

# Start services
echo "▶️  启动服务..."
docker compose -f docker-compose.prod.yaml --env-file .env.production up -d --build

# Wait for health check
echo "⏳ 等待服务就绪..."
sleep 10

# Check health
if curl -f http://localhost:8000/ > /dev/null 2>&1; then
    echo "✅ 部署成功！服务运行在 http://localhost:8000"
else
    echo "⚠️  服务可能未完全启动，请检查日志: docker compose -f docker-compose.prod.yaml logs app"
fi

echo "📋 查看日志: docker compose -f docker-compose.prod.yaml logs -f app"


