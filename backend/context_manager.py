import tiktoken
from typing import List, Dict, Optional
from models import Message
from logger_config import logger
import hashlib

class ContextManager:
    """
    智能上下文管理系统

    负责构建LLM调用的完整上下文，包括：
    - 系统提示词
    - RAG检索到的相关记忆
    - 完整的对话历史（智能截断以适应token限制）
    """

    def __init__(self, model_name: str = "qwen-plus"):
        """
        初始化上下文管理器

        Args:
            model_name: 使用的模型名称，用于确定token编码和上下文窗口大小
        """
        # 根据模型确定上下文窗口大小
        model_context_windows = {
            "qwen-plus": 32768,
            "qwen-max": 32768,
            "qwen-turbo": 32768,
            # 可以添加其他模型
        }

        self.model_name = model_name
        self.max_tokens = model_context_windows.get(model_name, 32768)

        # 预留空间：系统提示词 + 响应空间 + 安全边际
        self.system_prompt_buffer = 1000  # 系统提示词预留
        self.response_buffer = 2000       # 响应预留
        self.safety_margin = 500          # 安全边际

        # 初始化token编码器
        try:
            self.encoding = tiktoken.encoding_for_model(model_name)
        except KeyError:
            # 如果模型不在tiktoken中，使用gpt-4的编码器作为fallback
            self.encoding = tiktoken.encoding_for_model("gpt-4")

        # 添加简单的LRU缓存（用于重复的上下文构建）
        self._cache = {}
        self._cache_size = 100

        logger.info(f"ContextManager initialized with model: {model_name}, max_tokens: {self.max_tokens}")

    def _get_cache_key(self, system_prompt: str, messages: List[Message], rag_context: Optional[str]) -> str:
        """生成缓存键"""
        # 创建消息内容的哈希
        message_content = "".join([msg.content for msg in messages])
        cache_string = f"{system_prompt}|{message_content}|{rag_context or ''}"
        return hashlib.md5(cache_string.encode()).hexdigest()

    def build_context(self,
                     system_prompt: str,
                     messages: List[Message],
                     rag_context: Optional[str] = None) -> List[Dict[str, str]]:
        """
        构建完整的LLM上下文，包含降级机制和缓存

        Args:
            system_prompt: 系统提示词
            messages: 完整的对话历史
            rag_context: RAG检索到的相关记忆（可选）

        Returns:
            格式化的消息列表，可直接用于LLM调用
        """
        # 检查缓存
        cache_key = self._get_cache_key(system_prompt, messages, rag_context)
        if cache_key in self._cache:
            logger.debug("Context cache hit")
            return self._cache[cache_key]

        # 计算可用token数量
        available_tokens = (self.max_tokens -
                           self.system_prompt_buffer -
                           self.response_buffer -
                           self.safety_margin)

        if available_tokens <= 0:
            raise ValueError(f"模型 {self.model_name} 的上下文窗口太小，无法处理请求")

        try:
            # 构建基础上下文（系统消息）
            context_messages = [{"role": "system", "content": system_prompt}]
            used_tokens = len(self.encoding.encode(system_prompt))
            logger.debug(f"System prompt tokens: {used_tokens}")

            # 添加RAG上下文（如果存在且有足够空间）
            if rag_context and rag_context.strip():
                rag_message = {"role": "system", "content": f"用户提供的详细素材:\n{rag_context}"}
                rag_tokens = len(self.encoding.encode(rag_message["content"]))

                if used_tokens + rag_tokens <= available_tokens:
                    context_messages.append(rag_message)
                    used_tokens += rag_tokens
                    logger.debug(f"Added RAG context, tokens: {rag_tokens}")
                else:
                    # RAG内容太大，尝试截断
                    truncated_rag = self._truncate_content(
                        rag_context,
                        available_tokens - used_tokens
                    )
                    if truncated_rag:
                        rag_message["content"] = f"用户提供的详细素材:\n{truncated_rag}"
                        context_messages.append(rag_message)
                        used_tokens += len(self.encoding.encode(rag_message["content"]))
                        logger.warning(f"Truncated RAG context to fit token limit")

            # 添加对话历史（从最新到最旧，确保最近的对话优先保留）
            if messages:
                # 过滤掉空消息
                valid_messages = [msg for msg in messages if msg.content.strip()]
                logger.debug(f"Processing {len(valid_messages)} valid messages")

                # 从最新消息开始反向处理
                for message in reversed(valid_messages):
                    msg_content = message.content
                    msg_role = "assistant" if message.role == "ai" else message.role

                    msg_tokens = len(self.encoding.encode(msg_content))

                    # 检查是否有足够空间添加完整消息
                    if used_tokens + msg_tokens <= available_tokens:
                        # 插入到系统消息之后（保持时间顺序）
                        context_messages.insert(1, {
                            "role": msg_role,
                            "content": msg_content
                        })
                        used_tokens += msg_tokens
                    else:
                        # 空间不足，尝试截断当前消息
                        remaining_tokens = available_tokens - used_tokens
                        if remaining_tokens > 50:  # 至少保留50个token
                            truncated_content = self._truncate_content(
                                msg_content,
                                remaining_tokens
                            )
                            if truncated_content:
                                context_messages.insert(1, {
                                    "role": msg_role,
                                    "content": truncated_content
                                })
                                used_tokens += len(self.encoding.encode(truncated_content))
                                logger.warning(f"Truncated message to fit token limit")

                        # 停止添加更早的消息
                        break

            logger.info(f"Built context with {len(context_messages)} messages, total tokens: {used_tokens}")

            # 缓存结果
            if len(self._cache) >= self._cache_size:
                # 简单的LRU：移除第一个项目
                first_key = next(iter(self._cache))
                del self._cache[first_key]
            self._cache[cache_key] = context_messages

            return context_messages

        except Exception as e:
            logger.error(f"Context building error: {e}", exc_info=True)
            # 降级：只返回系统消息和最后一条用户消息
            try:
                last_user_message = ""
                if messages:
                    for msg in reversed(messages):
                        if msg.role == "user" and msg.content.strip():
                            last_user_message = msg.content
                            break

                fallback_context = [{"role": "system", "content": system_prompt}]
                if last_user_message:
                    fallback_context.append({"role": "user", "content": last_user_message})

                logger.warning("Using fallback context due to error")
                return fallback_context
            except Exception as e2:
                logger.error(f"Context fallback error: {e2}", exc_info=True)
                return [{"role": "system", "content": system_prompt}]

    def _truncate_content(self, content: str, max_tokens: int) -> str:
        """
        智能截断内容，保留关键信息

        截断策略：
        - 优先保留开头和结尾
        - 中间部分用省略号标记
        - 确保不超过指定token数

        Args:
            content: 要截断的内容
            max_tokens: 最大token数

        Returns:
            截断后的内容
        """
        if max_tokens <= 0:
            return ""

        tokens = self.encoding.encode(content)
        if len(tokens) <= max_tokens:
            return content

        # 计算保留的开头和结尾token数
        keep_tokens = max_tokens // 3
        if keep_tokens < 10:  # 至少保留10个token
            keep_tokens = 10

        # 确保总token数不超过限制
        total_keep = min(keep_tokens * 2 + 10, max_tokens)  # +10为省略号和空格
        actual_keep = (total_keep - 10) // 2

        if actual_keep <= 0:
            # 如果空间太小，只保留开头
            return self.encoding.decode(tokens[:max_tokens])

        start_tokens = tokens[:actual_keep]
        end_tokens = tokens[-actual_keep:] if actual_keep < len(tokens) else []

        # 创建省略号标记
        ellipsis_tokens = self.encoding.encode(" ... [内容已截断] ... ")

        # 组合截断后的内容
        truncated_tokens = start_tokens + ellipsis_tokens + end_tokens

        # 确保不超过最大token数
        if len(truncated_tokens) > max_tokens:
            truncated_tokens = truncated_tokens[:max_tokens]

        return self.encoding.decode(truncated_tokens)

    def estimate_tokens(self, text: str) -> int:
        """估算文本的token数量"""
        return len(self.encoding.encode(text))

    def get_available_tokens(self) -> int:
        """获取可用token数量（不包括系统提示词和响应空间）"""
        return (self.max_tokens -
                self.system_prompt_buffer -
                self.response_buffer -
                self.safety_margin)