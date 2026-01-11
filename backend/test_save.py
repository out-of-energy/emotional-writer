def test_save_function():
    """测试保存功能"""
    print("=== 测试保存功能 ===")

    session_id = "test_save_789"
    # 先进行点题
    requests.post(f"{BASE_URL}/chat", json={
        "session_id": session_id,
        "user_input": "测试保存"
    })

    # 然后保存
    response = requests.post(f"{BASE_URL}/chat", json={
        "session_id": session_id,
        "user_input": "保存"
    })
    print(f"保存功能响应: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"保存消息: {data['ai_message']}")

    print("=== 保存功能测试完成 ===\n")