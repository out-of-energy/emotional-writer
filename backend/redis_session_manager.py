import json
import redis
from typing import Optional, Dict
from models import SessionState
from dotenv import load_dotenv
import os
from logger_config import logger

load_dotenv()

class RedisSessionManager:
    """
    Redis会话管理器

    负责会话状态的持久化存储和检索
    """

    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.redis_client = redis.from_url(self.redis_url, decode_responses=True)
        self.session_prefix = "session:"

    def get_session(self, session_id: str) -> Optional[SessionState]:
        """
        获取会话状态，包含版本校验

        Args:
            session_id: 会话ID

        Returns:
            会话状态对象或None
        """
        try:
            session_data = self.redis_client.get(f"{self.session_prefix}{session_id}")
            if session_data:
                data = json.loads(session_data)
                logger.debug(f"Retrieved session data for {session_id}")

                # 版本校验和迁移
                session_state = self._validate_and_migrate_session(data)
                if session_state:
                    logger.info(f"Session {session_id} loaded successfully (version: {session_state.version})")
                return session_state
            else:
                logger.debug(f"No session found for {session_id}")
            return None
        except Exception as e:
            logger.error(f"Redis get error for session {session_id}: {e}", exc_info=True)
            return None

    def _validate_and_migrate_session(self, data: Dict) -> Optional[SessionState]:
        """
        验证会话数据并执行必要的迁移

        Args:
            data: 会话数据字典

        Returns:
            验证后的会话状态对象
        """
        current_version = "2.0"

        # 如果没有版本信息，默认为1.0（旧版本）
        session_version = data.get("version", "1.0")

        if session_version == current_version:
            # 当前版本，直接返回
            return SessionState(**data)
        elif session_version == "1.0":
            # 从1.0迁移到2.0
            logger.info(f"Migrating session from version {session_version} to {current_version}")
            data["version"] = current_version

            # 添加缺失的字段
            if "created_at" not in data:
                import time
                data["created_at"] = time.time()
            data["updated_at"] = time.time()

            return SessionState(**data)
        else:
            # 不支持的版本
            logger.error(f"Unsupported session version: {session_version}")
            return None

    def save_session(self, session_id: str, state: SessionState) -> bool:
        """
        保存会话状态

        Args:
            session_id: 会话ID
            state: 会话状态对象

        Returns:
            是否成功保存
        """
        try:
            # 更新时间戳
            import time
            state_dict = state.dict()
            state_dict["updated_at"] = time.time()

            session_data = json.dumps(state_dict)
            # 设置24小时过期
            self.redis_client.setex(f"{self.session_prefix}{session_id}", 3600*24, session_data)
            logger.info(f"Session {session_id} saved successfully (version: {state.version})")
            return True
        except Exception as e:
            logger.error(f"Redis save error for session {session_id}: {e}", exc_info=True)
            return False

    def delete_session(self, session_id: str) -> bool:
        """
        删除会话

        Args:
            session_id: 会话ID

        Returns:
            是否成功删除
        """
        try:
            # 同时删除RAG记忆
            from enhanced_memory_module import EnhancedMemoryModule
            memory_module = EnhancedMemoryModule()
            memory_module.delete_session_memories(session_id)

            result = bool(self.redis_client.delete(f"{self.session_prefix}{session_id}"))
            if result:
                logger.info(f"Session {session_id} deleted successfully")
            else:
                logger.warning(f"Session {session_id} not found for deletion")
            return result
        except Exception as e:
            logger.error(f"Redis delete error for session {session_id}: {e}", exc_info=True)
            return False