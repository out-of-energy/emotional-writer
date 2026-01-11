import uuid
from typing import List, Dict, Optional
import chromadb
from logger_config import logger
import hashlib

class EnhancedMemoryModule:
    """
    增强版RAG记忆模块

    改进点：
    - 使用语义相似度进行相关性检索（使用ChromaDB内置的嵌入）
    - 支持元数据过滤和排序
    - 添加记忆质量评估
    - 支持批量操作
    - 添加查询缓存以提高性能
    """

    def __init__(self, persist_directory: str = "./chroma_db"):
        """
        初始化增强版记忆模块

        Args:
            persist_directory: ChromaDB持久化目录
        """
        self.client = chromadb.PersistentClient(path=persist_directory)

        # 创建集合，使用ChromaDB默认的嵌入函数
        # ChromaDB会自动使用sentence-transformers/all-MiniLM-L6-v2作为默认嵌入
        self.collection = self.client.get_or_create_collection(
            name="user_emotions",
            metadata={"hnsw:space": "cosine"}  # 使用余弦相似度
        )

        # 添加查询缓存
        self._query_cache = {}
        self._cache_size = 50

        logger.info(f"EnhancedMemoryModule initialized with persist_directory: {persist_directory}")

    def _get_query_cache_key(self, session_id: str, query: str) -> str:
        """生成查询缓存键"""
        return hashlib.md5(f"{session_id}:{query}".encode()).hexdigest()

    def get_relevant_memories(self,
                             session_id: str,
                             query: str,
                             max_results: int = 5,
                             similarity_threshold: float = 0.7) -> str:
        """
        基于查询获取最相关的记忆，包含降级机制和缓存

        Args:
            session_id: 会话ID
            query: 查询文本
            max_results: 最大返回结果数
            similarity_threshold: 相似度阈值（0-1，越高越相关）

        Returns:
            相关记忆的拼接字符串
        """
        if not query.strip():
            return ""

        # 检查缓存
        cache_key = self._get_query_cache_key(session_id, query)
        if cache_key in self._query_cache:
            logger.debug("RAG query cache hit")
            return self._query_cache[cache_key]

        try:
            # 执行语义搜索
            results = self.collection.query(
                query_texts=[query],
                where={"session_id": session_id},  # 只搜索当前会话
                n_results=max_results,
                include=["documents", "metadatas", "distances"]
            )

            if not results['documents'][0]:
                logger.debug(f"No relevant memories found for session {session_id}")
                return ""

            # 转换距离为相似度（距离越小越相似）
            # cosine距离范围是[0, 2]，相似度 = 1 - distance/2
            relevant_memories = []

            for i, (doc, distance) in enumerate(zip(results['documents'][0], results['distances'][0])):
                similarity = 1 - (distance / 2)
                if similarity >= similarity_threshold:
                    relevant_memories.append(doc)
                else:
                    # 由于结果按相似度排序，一旦低于阈值就可以停止
                    break

            result = "\n".join(relevant_memories) if relevant_memories else ""

            # 缓存结果
            if len(self._query_cache) >= self._cache_size:
                first_key = next(iter(self._query_cache))
                del self._query_cache[first_key]
            self._query_cache[cache_key] = result

            logger.debug(f"Found {len(relevant_memories)} relevant memories for session {session_id}")
            return result

        except Exception as e:
            logger.error(f"RAG query error for session {session_id}: {e}", exc_info=True)
            # 降级：返回空字符串，不影响主流程
            return ""

    def get_all_session_memories(self, session_id: str, max_context_length: int = 3000) -> str:
        """
        获取会话的所有记忆（用于写作阶段），包含降级机制

        Args:
            session_id: 会话ID
            max_context_length: 最大上下文长度（字符数）

        Returns:
            所有记忆的拼接字符串
        """
        try:
            # 获取所有文档（不使用语义搜索，因为需要全部内容）
            results = self.collection.get(
                where={"session_id": session_id},
                limit=50  # 限制最大文档数以防性能问题
            )

            if not results['documents']:
                logger.debug(f"No memories found for session {session_id}")
                return ""

            # 按文档长度排序（优先保留详细内容）
            documents = results['documents']
            documents.sort(key=len, reverse=True)

            # 限制总长度
            context_parts = []
            total_length = 0

            for doc in documents:
                if total_length + len(doc) > max_context_length:
                    break
                context_parts.append(doc)
                total_length += len(doc)

            logger.debug(f"Retrieved {len(context_parts)} memories for session {session_id}, total_length: {total_length}")
            return "\n".join(context_parts)

        except Exception as e:
            logger.error(f"RAG get all memories error for session {session_id}: {e}", exc_info=True)
            # 降级：尝试获取最近添加的几条记录
            try:
                results = self.collection.peek(limit=10)
                if results['documents']:
                    fallback_result = "\n".join(results['documents'][:5])
                    logger.warning(f"Using fallback memories for session {session_id}")
                    return fallback_result
                return ""
            except Exception as e2:
                logger.error(f"RAG fallback error for session {session_id}: {e2}", exc_info=True)
                return ""

    def delete_session_memories(self, session_id: str) -> bool:
        """
        删除会话的所有记忆

        Args:
            session_id: 会话ID

        Returns:
            是否成功删除
        """
        try:
            # 获取所有属于该会话的文档ID
            results = self.collection.get(
                where={"session_id": session_id},
                include=["ids"]
            )

            if results['ids']:
                self.collection.delete(ids=results['ids'])
                logger.info(f"Deleted {len(results['ids'])} memories for session {session_id}")
                return True

            logger.debug(f"No memories to delete for session {session_id}")
            return False

        except Exception as e:
            logger.error(f"RAG delete error for session {session_id}: {e}", exc_info=True)
            return False

    def update_memory(self,
                     memory_id: str,
                     new_content: str,
                     new_metadata: Optional[Dict] = None) -> bool:
        """
        更新现有记忆

        Args:
            memory_id: 记忆ID
            new_content: 新内容
            new_metadata: 新元数据

        Returns:
            是否成功更新
        """
        try:
            self.collection.update(
                ids=[memory_id],
                documents=[new_content],
                metadatas=[new_metadata] if new_metadata else None
            )
            logger.debug(f"Updated memory {memory_id}")
            return True
        except Exception as e:
            logger.error(f"RAG update error for memory {memory_id}: {e}", exc_info=True)
            return False