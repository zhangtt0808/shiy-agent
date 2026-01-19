# GitHub 上传指南

## 准备工作

### 1. 确保敏感信息已忽略

检查 `.gitignore` 文件，确保以下内容不会被提交：

- `.env` 文件（包含 API 密钥等敏感信息）
- `node_modules/` 目录
- `__pycache__/` 目录
- 数据库文件（`.db`, `.sqlite` 等）
- 日志文件（`*.log`）

### 2. 创建环境变量示例文件

如果还没有，创建 `.env.example` 文件作为模板：

```bash
# .env.example
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/shiy_db
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4
EMBEDDING_API_KEY=your_embedding_api_key_here
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536
PROJECT_NAME=小拾 (Shiy)
VERSION=0.1.0
```

## 上传步骤

### 方法一：使用 Git 命令行（推荐）

#### 1. 初始化 Git 仓库（如果还没有）

```bash
# 在项目根目录执行
git init
```

#### 2. 添加所有文件到暂存区

```bash
git add .
```

#### 3. 提交更改

```bash
git commit -m "Initial commit: 小拾 (Shiy) - 记忆拾荒者项目"
```

#### 4. 在 GitHub 上创建新仓库

1. 访问 https://github.com/new
2. 填写仓库名称（例如：`shiy`）
3. 选择 Public 或 Private
4. **不要**勾选 "Initialize this repository with a README"（因为我们已经有了）
5. 点击 "Create repository"

#### 5. 添加远程仓库并推送

```bash
# 替换 YOUR_USERNAME 和 REPO_NAME 为你的实际值
git remote add origin https://github.com/YOUR_USERNAME/REPO_NAME.git

# 或者使用 SSH（如果已配置 SSH 密钥）
# git remote add origin git@github.com:YOUR_USERNAME/REPO_NAME.git

# 推送代码
git branch -M main
git push -u origin main
```

### 方法二：使用 GitHub Desktop

1. 下载并安装 [GitHub Desktop](https://desktop.github.com/)
2. 打开 GitHub Desktop
3. 点击 "File" → "Add Local Repository"
4. 选择项目目录
5. 点击 "Publish repository"
6. 填写仓库信息并发布

### 方法三：使用 VS Code

1. 在 VS Code 中打开项目
2. 点击左侧的源代码管理图标（或按 `Ctrl+Shift+G`）
3. 点击 "Initialize Repository"
4. 暂存所有更改（点击 "+" 或 `Ctrl+Enter`）
5. 提交更改（输入提交信息，按 `Ctrl+Enter`）
6. 点击 "..." → "Publish to GitHub"
7. 按照提示操作

## 验证上传

上传完成后，访问你的 GitHub 仓库页面，确认：

- ✅ 所有代码文件都已上传
- ✅ `.env` 文件**没有**被上传（检查文件列表）
- ✅ `node_modules/` 目录**没有**被上传
- ✅ README.md 文件存在且内容正确

## 后续操作

### 添加 .env.example 文件

创建 `.env.example` 文件，包含所有环境变量的模板（不包含真实密钥）：

```bash
# 复制 .env 文件作为模板（如果存在）
cp .env .env.example

# 然后手动编辑 .env.example，将所有敏感值替换为占位符
```

### 更新 README.md

确保 README.md 包含：
- 项目简介
- 安装步骤
- 使用方法
- 环境变量说明（引用 `.env.example`）

### 添加 LICENSE

如果需要，添加开源许可证文件（如 MIT、Apache 2.0 等）

### 设置 GitHub Actions（可选）

可以添加 CI/CD 工作流，自动运行测试、构建等。

## 常见问题

### Q: 如何更新代码到 GitHub？

```bash
git add .
git commit -m "描述你的更改"
git push
```

### Q: 如何从 GitHub 克隆项目？

```bash
git clone https://github.com/YOUR_USERNAME/REPO_NAME.git
cd REPO_NAME
```

### Q: 不小心提交了敏感信息怎么办？

1. 立即在 GitHub 上删除敏感文件
2. 使用 `git filter-branch` 或 `git filter-repo` 从历史记录中删除
3. 强制推送：`git push --force`
4. **重要**：如果密钥已泄露，立即更换所有 API 密钥

### Q: 如何添加 .gitignore 规则？

编辑 `.gitignore` 文件，添加要忽略的文件或目录：

```
# 示例
my_secret_file.txt
secret_directory/
```

## 安全建议

1. ✅ **永远不要**提交 `.env` 文件
2. ✅ 使用 `.env.example` 作为模板
3. ✅ 定期检查 `.gitignore` 文件
4. ✅ 如果密钥泄露，立即更换
5. ✅ 考虑使用 GitHub Secrets 存储 CI/CD 中的密钥

## 下一步

上传完成后，你可以：

1. 添加项目描述和标签
2. 设置 GitHub Pages（如果需要）
3. 添加 Issues 和 Pull Request 模板
4. 配置 GitHub Actions 进行自动化测试和部署
5. 邀请协作者

祝你上传顺利！🚀

