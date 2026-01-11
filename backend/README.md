# Emotional Writer - 后端服务

## 功能特性

- **引导式情感写作**：8步创作流程，从点题到完成
- **Redis会话持久化**：支持24小时会话保持
- **灵活的状态管理**：支持返回、跳过、保存、重置等操作
- **用户偏好配置**：可自定义写作风格、创意水平、主题数量
- **RAG记忆系统**：智能存储和检索用户提供的细节
- **安全防护**：API密钥验证、CORS配置、输入过滤
- **错误处理**：自动重试机制和友好的错误提示

## 环境配置

复制 `.env.example` 到 `.env` 并配置相应参数：

```bash
cp .env.example .env
```

### 必需配置
- `DASHSCOPE_API_KEY`: 阿里云DashScope API密钥
- `REDIS_URL`: Redis连接URL（默认: `redis://localhost:6379/0`）

### 可选配置
- `APP_SECRET_KEY`: 应用API密钥（生产环境必需）
- `ALLOWED_ORIGINS`: CORS允许的源（生产环境建议配置）

## 安装依赖

```bash
pip install -r requirements.txt
```

## 启动服务

```bash
# 开发模式
python main.py

# 或使用 uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## API 文档

启动服务后，访问 `http://localhost:8000/docs` 查看交互式API文档。

## API 端点

### POST /chat
**请求体:**
```json
{
  "session_id": "string",
  "user_input": "string",
  "preferences": {
    "writing_style": "balanced|emotional|analytical|concise",
    "creativity_level": 0.1-1.0,
    "max_topics": 2-6
  }
}
```

**特殊命令:**
- `返回` / `back`: 返回上一步
- `跳过` / `skip`: 跳过当前步骤
- `保存` / `save`: 保存当前进度
- `重置` / `reset`: 重置会话

### POST /reset
重置指定会话ID的会话状态。

### GET /health
健康检查端点。

## 生产部署建议

1. **配置Redis**: 确保Redis服务正常运行
2. **设置API密钥**: 配置 `APP_SECRET_KEY` 并在请求头中添加 `X-API-Key`
3. **限制CORS**: 配置 `ALLOWED_ORIGINS` 为具体的前端域名
4. **监控日志**: 监控应用日志和错误率
5. **备份ChromaDB**: 定期备份 `./chroma_db` 目录

## 测试

运行测试脚本验证功能：
```bash
python test_backend.py
```