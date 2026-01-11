from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from enum import Enum

class Message(BaseModel):
    """单条消息模型"""
    role: str  # "user" or "assistant"
    content: str
    timestamp: Optional[float] = None

class UserPreferences(BaseModel):
    """用户偏好设置"""
    writing_style: str = "balanced"  # balanced, emotional, analytical, concise
    creativity_level: float = 0.7    # 0.1-1.0
    max_topics: int = 4              # 2-6

class ChatRequest(BaseModel):
    """聊天请求模型 - 支持完整消息历史"""
    session_id: str
    messages: List[Message]  # 完整的消息历史
    preferences: Optional[UserPreferences] = None

class ChatResponse(BaseModel):
    """聊天响应模型"""
    session_id: str
    current_step: str  # 使用字符串而不是枚举，便于前端处理
    ai_message: str
    debug_info: Optional[dict] = None
    preferences: Optional[UserPreferences] = None

# 会话状态模型
class Step(str, Enum):
    ANCHOR = "1_ANCHOR"
    EMOTION_MINING = "2_EMOTION_MINING"
    FRAMEWORK = "3_FRAMEWORK"
    TOPIC_LIST = "4_TOPIC_LIST"
    DEEP_DIVE = "5_DEEP_DIVE"
    DRAFTING = "6_DRAFTING"
    POLISHING = "7_POLISHING"
    FINISHED = "8_FINISHED"

class SessionState(BaseModel):
    """会话状态模型"""
    version: str = "2.0"  # 版本号，用于兼容性检查
    step: Step
    data: Dict[str, Any]
    topic_queue: List[str]
    current_topic: Optional[str]
    preferences: UserPreferences
    saved_draft: Optional[str] = None
    created_at: float = None
    updated_at: float = None

    def __init__(self, **data):
        # 自动设置时间戳
        import time
        if 'created_at' not in data:
            data['created_at'] = time.time()
        data['updated_at'] = time.time()
        super().__init__(**data)