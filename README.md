# Emotional Writer

Emotional Writer is an AI-powered guided writing assistant that helps users transform emotional fragments into high-quality, authentic articles through an 8-step structured workflow. The system combines deep emotional guidance with strict reality constraints to ensure content is both meaningful and factually accurate.

![Emotional Writer Architecture](https://img.shields.io/badge/Backend-FastAPI-005571?style=flat&logo=fastapi)
![Frontend](https://img.shields.io/badge/Frontend-Next.js-000000?style=flat&logo=next.js)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

## Features

### Backend API Service
- **Guided Emotional Writing**: 8-step structured workflow from topic anchoring to final polishing
- **Reality-Constrained AI**: Strict adherence to physiological and physical reality while maintaining emotional depth
- **Session Persistence**: 24-hour session storage with Redis + fallback memory management
- **Flexible State Management**: Support for back, skip, save, and reset operations during the writing process
- **User Preferences**: Customizable writing style, creativity level, and topic count
- **RAG Memory System**: Intelligent storage and retrieval of user-provided details using ChromaDB
- **Security**: API key authentication, CORS configuration, and input validation
- **Error Handling**: Automatic retry mechanisms with user-friendly error messages

### Frontend Application
- **Interactive Writing Interface**: Step-by-step guided experience with real-time AI responses
- **Session Management**: Seamless navigation between writing steps with progress tracking
- **Preference Configuration**: User-friendly controls for writing style and creativity settings
- **Responsive Design**: Works across desktop and mobile devices

## Architecture

The application follows a monorepo structure with two main components:

```
emotional-writer/
├── backend/          # FastAPI backend service
│   ├── main.py       # Main application entry point
│   ├── models.py     # Pydantic data models
│   ├── enhanced_workflow_engine.py  # Core writing workflow logic
│   └── ...           # Additional backend modules
├── frontend/         # Next.js frontend application
│   ├── app/          # Next.js App Router pages
│   └── ...           # Frontend components and assets
├── chroma_db/        # Vector database storage for RAG memory
└── README.md         # This file
```

### System Architecture Diagram

```mermaid
graph TD
    subgraph Frontend["Frontend (Next.js)"]
        A[User Interface]
        B[React Components]
        C[State Management]
    end

    subgraph Backend["Backend (FastAPI)"]
        D[API Endpoints]
        E[Enhanced Workflow Engine]
        F[Fallback Session Manager]
        G[Enhanced Memory Module]
        H[Context Manager]
    end

    subgraph External["External Services"]
        I[DeepSeek API]
        J[Redis]
        K[ChromaDB]
    end

    %% Connections
    A -->|HTTP Requests| D
    D --> E
    E --> F
    E --> G
    E --> H
    H -->|Build Context| I
    F -->|Primary Storage| J
    F -->|Fallback Storage| F["In-Memory Storage"]
    G -->|Vector Storage| K
    I -->|AI Responses| E

    %% Styling
    classDef frontend fill:#4CAF50,stroke:#388E3C,color:white;
    classDef backend fill:#2196F3,stroke:#0D47A1,color:white;
    classDef external fill:#FF9800,stroke:#E65100,color:white;

    class A,B,C frontend
    class D,E,F,G,H backend
    class I,J,K external
```

### User Interaction Sequence Diagram

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant Backend
    participant Workflow
    participant SessionMgr
    participant MemoryModule
    participant ContextMgr
    participant LLM

    User->>Frontend: 输入主题/消息
    Frontend->>Backend: POST /chat (完整消息历史)
    Backend->>Workflow: process(session_id, messages, preferences)

    alt 新会话
        Workflow->>SessionMgr: get_session(session_id)
        SessionMgr-->>Workflow: null
        Workflow->>SessionMgr: 创建新会话状态(ANCHOR)
    else 现有会话
        Workflow->>SessionMgr: get_session(session_id)
        SessionMgr-->>Workflow: 会话状态
    end

    Workflow->>Workflow: 确定当前步骤
    Workflow->>MemoryModule: get_rag_context(session_id, current_step, messages)
    MemoryModule->>ChromaDB: 查询相关记忆
    ChromaDB-->>MemoryModule: 相关记忆内容
    MemoryModule-->>Workflow: RAG上下文

    Workflow->>ContextMgr: build_context(system_prompt, messages, rag_context)
    ContextMgr-->>Workflow: 格式化消息列表

    Workflow->>LLM: 调用DeepSeek API
    LLM-->>Workflow: AI响应

    Workflow->>Workflow: 更新会话状态
    Workflow->>SessionMgr: save_session(session_id, state)

    Workflow-->>Backend: 处理结果
    Backend-->>Frontend: JSON响应
    Frontend->>User: 显示AI回复和当前步骤
```

## Prerequisites

- Python 3.8+
- Node.js 18+
- Redis server (for production deployment)
- DeepSeek API key (or compatible OpenAI-compatible API)

## Installation

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create and configure your environment file:
```bash
cp .env.example .env
```

3. Edit the `.env` file with your configuration:
```env
# Required
DEEPSEEK_API_KEY=your_deepseek_api_key_here

# Optional (default values shown)
REDIS_URL=redis://localhost:6379/0
APP_SECRET_KEY=your_production_secret_key_here
ALLOWED_ORIGINS=http://localhost:3000,https://your-frontend-domain.com
```

4. Install Python dependencies:
```bash
pip install -r requirements.txt
```

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install Node.js dependencies:
```bash
npm install
# or
yarn install
# or
pnpm install
```

## Development

### Running Backend
```bash
# From backend directory
python main.py

# Or using uvicorn directly
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The backend will be available at `http://localhost:8000`.

### Running Frontend
```bash
# From frontend directory
npm run dev
# or
yarn dev
# or
pnpm dev
```

The frontend will be available at `http://localhost:3000`.

### API Documentation
Once the backend is running, access the interactive API documentation at:
- `http://localhost:8000/docs` (Swagger UI)
- `http://localhost:8000/redoc` (ReDoc)

## API Endpoints

### POST /chat
Process user input through the emotional writing workflow.

**Request Body:**
```json
{
  "session_id": "unique-session-id",
  "messages": [
    {
      "role": "user",
      "content": "user message content"
    }
  ],
  "preferences": {
    "writing_style": "balanced|emotional|analytical|concise",
    "creativity_level": 0.7,
    "max_topics": 4
  }
}
```

**Special Commands:**
- `back` / `return`: Go back to previous step
- `skip`: Skip current step
- `save`: Save current progress
- `reset`: Reset entire session

**Response:**
```json
{
  "session_id": "unique-session-id",
  "current_step": "current_workflow_step",
  "ai_message": "AI response content",
  "debug_info": {},
  "preferences": {
    "writing_style": "balanced",
    "creativity_level": 0.7,
    "max_topics": 4
  }
}
```

### POST /reset
Reset a specific session.

**Request Body:**
```json
{
  "session_id": "unique-session-id"
}
```

### GET /health
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "model": "deepseek-chat"
}
```

## Production Deployment

### Backend Recommendations
1. **Configure Redis**: Ensure Redis service is running and accessible
2. **Set API Key**: Configure `APP_SECRET_KEY` and include `X-API-Key` header in requests
3. **Secure CORS**: Set `ALLOWED_ORIGINS` to specific frontend domains
4. **Monitor Logs**: Implement log monitoring and error tracking
5. **Backup ChromaDB**: Regularly backup the `./chroma_db` directory

### Frontend Deployment
Deploy the Next.js application using Vercel (recommended) or any Node.js hosting platform.

### Environment Variables for Production

**Backend (.env):**
```env
DEEPSEEK_API_KEY=your_production_api_key
REDIS_URL=redis://production-redis-url:6379/0
APP_SECRET_KEY=strong_random_secret_key_here
ALLOWED_ORIGINS=https://your-production-frontend.com,https://www.your-production-frontend.com
```

## Testing

Run backend tests to verify functionality:
```bash
cd backend
python test_backend.py
```

## Security Considerations

- **API Authentication**: Production deployments require `X-API-Key` header
- **CORS Protection**: Restrict `ALLOWED_ORIGINS` to trusted domains only
- **Input Validation**: All user inputs are validated and sanitized
- **Reality Constraints**: AI responses are constrained by physiological and physical reality rules
- **Content Safety**: System refuses to generate illegal, hateful, or explicit content

## Writing Philosophy

Emotional Writer follows a strict writing philosophy that prioritizes authenticity over artificial embellishment:

1. **Reality First**: Never compromise basic physiological or physical facts for literary effect
2. **Show, Don't Tell**: Use actions, environment, and realistic physiological reactions to convey emotion
3. **Authentic Voice**: Adapt to user's language patterns rather than imposing AI-generated style
4. **User Sovereignty**: User-defined "truth" takes precedence over AI-generated "beauty"
5. **Minimalist Approach**: Prefer simple, honest expression over complex metaphorical constructions

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/) for the backend
- Powered by [DeepSeek](https://deepseek.com/) AI models
- Frontend built with [Next.js](https://nextjs.org/)
- Vector storage with [ChromaDB](https://www.trychroma.com/)
- Session management with [Redis](https://redis.io/)