from typing import List, Optional, Dict, Any
from models import Message, UserPreferences, SessionState, Step
from context_manager import ContextManager
from enhanced_memory_module import EnhancedMemoryModule
from fallback_session_manager import FallbackSessionManager
from logger_config import logger
import time

class EnhancedWorkflowEngine:
    """
    增强版工作流引擎

    集成智能上下文管理和RAG系统，提供真正的上下文连续性
    """

    def __init__(self, model_name: str = "qwen-plus"):
        self.context_manager = ContextManager(model_name)
        self.memory_module = EnhancedMemoryModule()
        self.session_manager = FallbackSessionManager()
        self.model_name = model_name
        logger.info(f"EnhancedWorkflowEngine initialized with model: {model_name}")

    def process(self,
                session_id: str,
                messages: List[Message],
                preferences: Optional[UserPreferences] = None) -> Dict[str, Any]:
        """
        处理用户请求

        Args:
            session_id: 会话ID
            messages: 完整的消息历史
            preferences: 用户偏好设置

        Returns:
            包含AI回复和状态信息的字典
        """
        start_time = time.time()
        logger.info(f"Processing request for session: {session_id}")

        try:
            # 获取或初始化会话状态
            state = self.session_manager.get_session(session_id)
            if state is None:
                init_preferences = preferences or UserPreferences()
                state = SessionState(
                    step=Step.ANCHOR,
                    data={},
                    topic_queue=[],
                    current_topic=None,
                    preferences=init_preferences
                )
                logger.info(f"Initialized new session: {session_id}")

            # 验证会话状态的完整性
            if not self._validate_session_state(state):
                logger.warning(f"Invalid session state for {session_id}, resetting")
                init_preferences = preferences or UserPreferences()
                state = SessionState(
                    step=Step.ANCHOR,
                    data={},
                    topic_queue=[],
                    current_topic=None,
                    preferences=init_preferences
                )

            # 更新用户偏好
            if preferences:
                state.preferences = preferences

            # 确定当前步骤
            current_step = self._determine_current_step(messages, state)

            # 构建RAG上下文（按需）
            rag_context = self._get_rag_context(session_id, current_step, messages)

            # 构建动态系统提示词
            system_prompt = self._build_dynamic_system_prompt(state, current_step)

            # 构建完整上下文
            context_messages = self.context_manager.build_context(
                system_prompt, messages, rag_context
            )

            # 调用LLM
            ai_response = self._call_llm_with_context(context_messages, state.preferences.creativity_level)

            # 更新会话状态
            self._update_session_state(state, current_step, messages, ai_response)

            # 保存会话状态
            self.session_manager.save_session(session_id, state)

            processing_time = time.time() - start_time
            logger.info(f"Request processed successfully for session: {session_id} in {processing_time:.2f}s")

            return {
                "session_id": session_id,
                "current_step": current_step.value,
                "ai_message": ai_response,
                "debug_info": {
                    "context_length": len(context_messages),
                    "rag_context_length": len(rag_context) if rag_context else 0,
                    "current_step": current_step.value,
                    "session_version": state.version,
                    "processing_time": processing_time
                }
            }

        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Error processing request for session {session_id}: {str(e)}", exc_info=True)
            raise

    def _validate_session_state(self, state: SessionState) -> bool:
        """
        验证会话状态的完整性

        Args:
            state: 会话状态对象

        Returns:
            是否有效
        """
        try:
            # 检查必需字段
            if not isinstance(state.step, Step):
                return False

            if not isinstance(state.data, dict):
                return False

            if not isinstance(state.topic_queue, list):
                return False

            if not isinstance(state.preferences, UserPreferences):
                return False

            # 检查步骤值的有效性
            valid_steps = [step.value for step in Step]
            if state.step.value not in valid_steps:
                return False

            # 检查偏好设置的有效性
            if not (0.1 <= state.preferences.creativity_level <= 1.0):
                return False

            if not (2 <= state.preferences.max_topics <= 6):
                return False

            return True

        except Exception as e:
            print(f"❌ 会话状态验证错误: {e}")
            return False

    def _determine_current_step(self, messages: List[Message], state: SessionState) -> Step:
        """
        根据消息历史和当前状态确定当前步骤

        Args:
            messages: 消息历史
            state: 当前会话状态

        Returns:
            当前步骤
        """
        # 如果有特殊命令，处理它们
        if messages and messages[-1].role == "user":
            user_input = messages[-1].content.strip().lower()
            if user_input in ["back", "返回", "上一步"]:
                return self._handle_back_command(state)
            elif user_input in ["skip", "跳过"]:
                return self._handle_skip_command(state)
            elif user_input in ["save", "保存"]:
                return self._handle_save_command(state)
            elif user_input in ["reset", "重置"]:
                return self._handle_reset_command(state)

        # 否则返回当前状态的步骤
        return state.step

    def _get_rag_context(self, session_id: str, current_step: Step, messages: List[Message]) -> Optional[str]:
        """
        根据当前步骤获取RAG上下文

        Args:
            session_id: 会话ID
            current_step: 当前步骤
            messages: 消息历史

        Returns:
            RAG上下文字符串或None
        """
        if current_step in [Step.DRAFTING, Step.POLISHING]:
            # 写作阶段：获取所有记忆
            return self.memory_module.get_all_session_memories(session_id)
        elif current_step == Step.DEEP_DIVE:
            # 深挖阶段：获取与当前查询相关的记忆
            if messages and messages[-1].role == "user":
                query = messages[-1].content
                # 同时保存当前用户输入到记忆库
                self.memory_module.add_memory(session_id, query)
                return self.memory_module.get_relevant_memories(session_id, query)
        elif current_step in [Step.EMOTION_MINING, Step.TOPIC_LIST]:
            # 情绪挖掘和主题列表阶段：获取相关记忆以提供更好的引导
            if messages:
                # 使用最近几条消息作为查询
                recent_content = " ".join([
                    msg.content for msg in messages[-3:]
                    if msg.role == "user" and msg.content.strip()
                ])
                if recent_content:
                    return self.memory_module.get_relevant_memories(session_id, recent_content)

        return None

    def _build_dynamic_system_prompt(self, state: SessionState, current_step: Step) -> str:
        """
        构建动态系统提示词

        Args:
            state: 会话状态
            current_step: 当前步骤

        Returns:
            动态系统提示词
        """
        from main import GLOBAL_SYSTEM_PROMPT

        # 基础系统提示词
        prompt = GLOBAL_SYSTEM_PROMPT

        # 添加当前步骤的特定指令
        step_instructions = {
            Step.ANCHOR: "用户将提供创作主题。使用苏格拉底助产术提出2-3个深入的问题来探索其核心情感。",
            Step.EMOTION_MINING: "基于用户的情感描述，生成结构化框架并提取关键主题。",
            Step.TOPIC_LIST: "准备深入探讨提取的主题，等待用户确认开始。",
            Step.DEEP_DIVE: "针对当前主题提出一个聚焦于感官细节的问题，引导用户可视化场景或感受。",
            Step.DRAFTING: "基于收集的所有素材撰写完整文章，严格遵循'展示而非告知'原则。",
            Step.POLISHING: "对初稿进行大师级润色，改善节奏、去除冗余、确保情感共鸣。",
            Step.FINISHED: "创作已完成，等待用户的新指令。"
        }

        step_instruction = step_instructions.get(current_step, "")
        if step_instruction:
            prompt += f"\n\n【当前任务】\n{step_instruction}"

        # 添加用户偏好信息
        if state.preferences:
            prompt += f"\n\n【用户偏好】\n写作风格: {state.preferences.writing_style}\n创意水平: {state.preferences.creativity_level}"

        return prompt

    def _call_llm_with_context(self, context_messages: List[Dict[str, str]], temperature: float) -> str:
        """
        使用构建好的上下文调用LLM，包含降级机制

        Args:
            context_messages: 构建好的上下文消息
            temperature: 创意温度

        Returns:
            LLM的回复
        """
        from main import client, MODEL_NAME

        try:
            completion = client.chat.completions.create(
                model=MODEL_NAME,
                messages=context_messages,
                temperature=temperature,
                max_tokens=2000,
            )
            return completion.choices[0].message.content
        except Exception as e:
            print(f"❌ LLM API Error: {e}")

            # 降级机制1：尝试使用更低的temperature
            try:
                print("🔄 尝试降级：使用更低的temperature")
                completion = client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=context_messages,
                    temperature=max(0.1, temperature - 0.3),
                    max_tokens=1500,
                )
                return completion.choices[0].message.content
            except Exception as e2:
                print(f"❌ 降级失败: {e2}")

                # 降级机制2：简化上下文（只保留最近3条消息）
                try:
                    print("🔄 尝试降级：简化上下文")
                    simplified_context = [context_messages[0]]  # 保留系统消息
                    if len(context_messages) > 4:
                        simplified_context.extend(context_messages[-3:])  # 最近3条
                    else:
                        simplified_context.extend(context_messages[1:])

                    completion = client.chat.completions.create(
                        model=MODEL_NAME,
                        messages=simplified_context,
                        temperature=0.3,
                        max_tokens=1000,
                    )
                    return completion.choices[0].message.content
                except Exception as e3:
                    print(f"❌ 简化上下文失败: {e3}")
                    return "灵感连接暂时中断，请稍后重试。您可以输入'保存'来保留当前进度。"

    def _update_session_state(self, state: SessionState, current_step: Step, messages: List[Message], ai_response: str):
        """
        更新会话状态

        Args:
            state: 会话状态
            current_step: 当前步骤
            messages: 消息历史
            ai_response: AI回复
        """
        # 特殊命令处理已经在_determine_current_step中处理
        # 这里主要处理正常的步骤流转

        if current_step == Step.ANCHOR and messages and messages[-1].role == "user":
            # 从点题进入情绪挖掘
            state.data["title"] = messages[-1].content
            state.step = Step.EMOTION_MINING

        elif current_step == Step.EMOTION_MINING:
            # 从情绪挖掘进入框架生成和主题提取
            # 注意：实际的框架生成在LLM调用中完成，这里只更新状态
            state.step = Step.TOPIC_LIST

        elif current_step == Step.TOPIC_LIST:
            # 准备进入深挖阶段
            if state.topic_queue:
                state.current_topic = state.topic_queue.pop(0)
                state.step = Step.DEEP_DIVE

        elif current_step == Step.DEEP_DIVE:
            # 深挖循环逻辑
            if state.topic_queue:
                state.current_topic = state.topic_queue.pop(0)
                # 保持在DEEP_DIVE状态
            else:
                state.step = Step.DRAFTING

        elif current_step == Step.DRAFTING:
            # 保存初稿并进入润色阶段
            state.data["draft"] = ai_response
            state.saved_draft = ai_response
            state.step = Step.POLISHING

        elif current_step == Step.POLISHING:
            # 保存最终稿件并标记完成
            state.saved_draft = ai_response
            state.step = Step.FINISHED

        # 其他步骤保持当前状态

    def _handle_back_command(self, state: SessionState) -> Step:
        """处理返回命令"""
        back_mapping = {
            Step.EMOTION_MINING: Step.ANCHOR,
            Step.TOPIC_LIST: Step.EMOTION_MINING,
            Step.DEEP_DIVE: Step.TOPIC_LIST,
            Step.DRAFTING: Step.DEEP_DIVE,
            Step.POLISHING: Step.DRAFTING,
            Step.FINISHED: Step.POLISHING
        }
        if state.step in back_mapping:
            state.step = back_mapping[state.step]
        return state.step

    def _handle_skip_command(self, state: SessionState) -> Step:
        """处理跳过命令"""
        if state.step == Step.DEEP_DIVE:
            if state.topic_queue:
                state.current_topic = state.topic_queue.pop(0)
                # 保持在DEEP_DIVE状态
            else:
                state.step = Step.DRAFTING
        return state.step

    def _handle_save_command(self, state: SessionState) -> Step:
        """处理保存命令"""
        # 保存命令不改变步骤，只是触发保存操作
        return state.step

    def _handle_reset_command(self, state: SessionState) -> Step:
        """处理重置命令"""
        # 重置命令会在API层处理，这里返回ANCHOR
        return Step.ANCHOR