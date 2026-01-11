#!/usr/bin/env python3
"""
快速测试脚本：验证核心功能
"""

import requests
import json
import time

# 配置
BASE_URL = "http://localhost:8000"
SESSION_ID = "test_session_123"

def test_health_check():
    """测试健康检查"""
    print("=== 测试健康检查 ===")

    response = requests.get(f"{BASE_URL}/health")
    print(f"健康检查响应: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"状态: {data}")

    print("=== 健康检查测试完成 ===\n")

def test_basic_flow():
    """测试基本创作流程"""
    print("=== 测试基本创作流程 ===")

    messages = [{"role": "user", "content": "秋天的怀念"}]

    # 1. 点题
    response = requests.post(f"{BASE_URL}/chat", json={
        "session_id": SESSION_ID,
        "messages": messages
    })
    print(f"1. 点题响应: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"   AI回复: {data['ai_message'][:100]}...")

    print("=== 基本流程测试完成 ===\n")

if __name__ == "__main__":
    try:
        test_health_check()
        test_basic_flow()
        print("✅ 快速测试完成！")
    except Exception as e:
        print(f"❌ 测试失败: {e}")