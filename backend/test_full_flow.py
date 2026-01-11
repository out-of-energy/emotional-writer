import requests
import uuid
import sys
import time

# 配置
BASE_URL = "http://127.0.0.1:8000"
SESSION_ID = f"test_user_{str(uuid.uuid4())[:8]}"

def print_ai(step, message):
    print(f"\n🤖 AI [阶段: {step}]:")
    print(f"{'-'*40}")
    print(message.strip())
    print(f"{'-'*40}")

def send_chat(text):
    try:
        resp = requests.post(f"{BASE_URL}/chat", json={
            "session_id": SESSION_ID,
            "user_input": text
        })
        resp.raise_for_status()
        data = resp.json()
        return data
    except Exception as e:
        print(f"❌ 请求失败: {e}")
        sys.exit(1)

def run_test():
    print(f"🚀 开始测试会话 (ID: {SESSION_ID})")
    
    # --- Step 1: 启动/点题 ---
    topic = "关于“35岁程序员的焦虑与出路”"
    print(f"\n🟢 我 (Step 1): {topic}")
    data = send_chat(topic)
    print_ai(data['current_step'], data['ai_message'])

    # --- Step 2: 情绪挖掘 ---
    emotion = "感到一种被时代抛弃的无力感，但也有一种想重头再来的冲动。很矛盾。"
    print(f"\n🟢 我 (Step 2): {emotion}")
    data = send_chat(emotion)
    print_ai(data['current_step'], data['ai_message'])

    # --- Step 3 & 4 是自动的，现在应该进入 Step 5 (Deep Dive) ---
    
    # --- Step 5: 循环对话 (Deep Dive) ---
    # 我们模拟聊 2-3 轮，直到 AI 说可以生成了
    while "5_DEEP_DIVE" in data['current_step']:
        # 获取 AI 的问题，模拟回答
        user_reply = input("\n🟢 请输入针对 AI 问题的回答 (或直接回车使用默认值): ")
        if not user_reply:
            user_reply = "那是一个阴雨天，我坐在空荡荡的办公室里，看着屏幕上的代码，突然觉得它们很陌生。"
        
        data = send_chat(user_reply)
        print_ai(data['current_step'], data['ai_message'])

    # --- Step 6: 生成初稿 ---
    # 此时 data['current_step'] 应该是 6_DRAFTING
    if "6_DRAFTING" in data['current_step']:
        print("\n⚡️ 正在生成初稿 (触发 RAG 读取)...")
        # Step 5 结束时，AI 提示输入 'Generate'，但根据代码逻辑，
        # 在 DRAFTING 状态下，用户的任何输入都会触发生成。
        data = send_chat("Generate Draft") 
        print_ai(data['current_step'], data['ai_message'])

    # --- Step 7: 润色优化 ---
    if "7_POLISHING" in data['current_step']:
        print("\n✨ 正在申请润色...")
        # 发送指令进行润色
        data = send_chat("Polish")
        print_ai(data['current_step'], data['ai_message'])

    print("\n✅ 测试结束！检查上方输出是否包含最终润色后的文章。")

if __name__ == "__main__":
    run_test()