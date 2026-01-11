"use client";

import { useState, useRef, useEffect } from "react";
import { Send, Sparkles, BookOpen, PenTool, RotateCcw } from "lucide-react";
import ReactMarkdown from "react-markdown";

// 定义后端返回的数据结构
type Step = "1_ANCHOR" | "2_EMOTION_MINING" | "3_FRAMEWORK" | "4_TOPIC_LIST" | "5_DEEP_DIVE" | "6_DRAFTING" | "7_POLISHING" | "8_FINISHED";

interface ChatResponse {
  session_id: string;
  current_step: Step;
  ai_message: string;
  debug_info?: Record<string, unknown>;
}

// 与后端Message模型保持一致
interface Message {
  role: "user" | "assistant"; // 后端使用"assistant"而不是"ai"
  content: string;
  step?: Step;
}


export default function Home() {
  const [sessionId, setSessionId] = useState<string>(() => "sess_" + Math.random().toString(36).substring(7));
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", content: "你好，我是你的情感写作助手。请告诉我你想写的【主题】，我们一起赋予它灵魂。" }
  ]);
  const [loading, setLoading] = useState(false);
  const [currentStep, setCurrentStep] = useState<Step>("1_ANCHOR");
  const [artifact, setArtifact] = useState<string>(""); // 存放右侧显示的内容（草稿/成品）

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;

    const userMsg: Message = { role: "user", content: input };
    const updatedMessages = [...messages, userMsg];
    setInput("");
    setMessages(updatedMessages);
    setLoading(true);

    try {
      // 发送完整的消息历史给后端
      const res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: sessionId,
          messages: updatedMessages, // 完整消息历史
          // 可以添加用户偏好设置
          preferences: {
            writing_style: "balanced",
            creativity_level: 0.7,
            max_topics: 4
          }
        }),
      });

      const data: ChatResponse = await res.json();

      // 创建AI回复消息
      const aiMessage: Message = {
        role: "assistant",
        content: data.ai_message,
        step: data.current_step
      };

      setMessages(prev => [...prev, aiMessage]);
      setCurrentStep(data.current_step);

      // --- 关键逻辑：提取文章内容到右侧 ---
      // 如果 AI 的回复中包含【】包裹的长文本，或者处于写作/润色阶段，尝试提取显示到右侧
      if (data.current_step === "6_DRAFTING" || data.current_step === "7_POLISHING" || data.current_step === "8_FINISHED") {
        // 简单的提取逻辑：把 AI 回复直接放到右侧看板，方便阅读
        // 进阶做法：后端应该单独返回 draft 字段，这里先用 message 代替
        setArtifact(data.ai_message);
      }

    } catch (error) {
      console.error(error);
      const errorMsg: Message = {
        role: "assistant",
        content: "⚠️ 连接灵魂的通道暂时拥堵 (API Error)，请检查后端是否启动。"
      };
      setMessages(prev => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  };

  const resetSession = async () => {
    const newId = "sess_" + Math.random().toString(36).substring(7);
    setSessionId(newId);
    setMessages([{ role: "assistant", content: "会话已重置。请告诉我一个新的主题。" }]);
    setArtifact("");
    setCurrentStep("1_ANCHOR");
    await fetch("http://127.0.0.1:8000/reset?session_id=" + sessionId, { method: "POST" });
  };

  return (
    <main className="flex h-screen bg-gray-50 text-gray-800 font-sans">
      {/* --- 左侧：聊天区 (The Soul) --- */}
      <div className={`flex flex-col h-full border-r bg-white transition-all duration-300 ${artifact ? "w-1/2" : "w-full max-w-3xl mx-auto border-x"}`}>
        
        {/* Header */}
        <header className="p-4 border-b flex justify-between items-center bg-white z-10">
          <div className="flex items-center gap-2">
            <Sparkles className="text-purple-600 w-5 h-5" />
            <h1 className="font-bold text-lg text-gray-900">Soul Writer <span className="text-xs font-normal text-gray-400">v1.0</span></h1>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className={`px-2 py-1 rounded-full ${loading ? "bg-yellow-100 text-yellow-700" : "bg-green-100 text-green-700"}`}>
              {currentStep?.replace(/^\d_/, "") || "准备中..."}
            </span>
            <button onClick={resetSession} className="p-2 hover:bg-gray-100 rounded-full text-gray-500" title="重置">
              <RotateCcw className="w-4 h-4" />
            </button>
          </div>
        </header>

        {/* Message List */}
        <div className="flex-1 overflow-y-auto p-4 space-y-6">
          {messages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[85%] rounded-2xl p-4 shadow-sm whitespace-pre-wrap leading-relaxed ${
                msg.role === "user" 
                  ? "bg-gray-900 text-white rounded-tr-none" 
                  : "bg-gray-100 text-gray-800 rounded-tl-none border border-gray-200"
              }`}>
                {msg.role === "assistant" ? <ReactMarkdown>{msg.content}</ReactMarkdown> : msg.content}
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex justify-start">
              <div className="bg-gray-50 text-gray-400 rounded-2xl p-4 text-sm animate-pulse">
                正在思考结构与修辞...
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-4 border-t bg-white">
          <div className="relative flex items-center">
            <input
              type="text"
              className="w-full bg-gray-50 border border-gray-200 rounded-xl py-4 pl-4 pr-12 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:bg-white transition-all shadow-sm"
              placeholder="输入你的想法..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && sendMessage()}
              disabled={loading}
            />
            <button 
              onClick={sendMessage}
              disabled={loading || !input.trim()}
              className="absolute right-2 p-2 bg-gray-900 text-white rounded-lg hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
          <p className="text-center text-xs text-gray-400 mt-2">
            AI 将引导你完成 7 步创作法 · 内容由 RAG 记忆增强
          </p>
        </div>
      </div>

      {/* --- 右侧：作品预览区 (The Dream) --- */}
      {/* 只有当有 artifact 内容时才显示 */}
      {artifact && (
        <div className="w-1/2 h-full bg-gray-50 border-l p-8 overflow-y-auto hidden md:block animate-in slide-in-from-right-10 duration-500">
          <div className="max-w-2xl mx-auto bg-white shadow-xl min-h-[80vh] p-12 rounded-sm relative">
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-purple-500 to-pink-500"></div>
            <div className="mb-8 flex items-center gap-2 text-purple-600 opacity-50">
              <BookOpen className="w-5 h-5" />
              <span className="text-sm font-medium tracking-widest uppercase">Draft Preview</span>
            </div>
            
            <article className="prose prose-slate prose-lg max-w-none font-serif leading-loose">
              <ReactMarkdown>{artifact}</ReactMarkdown>
            </article>

            <div className="mt-12 pt-8 border-t flex justify-between text-sm text-gray-400">
              <div className="flex items-center gap-2">
                <PenTool className="w-4 h-4" />
                <span>AI Ghostwriter</span>
              </div>
              <span>{new Date().toLocaleDateString()}</span>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}