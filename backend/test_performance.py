#!/usr/bin/env python3
"""
性能测试和压力测试脚本
"""

import requests
import time
import threading
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed
import uuid

# 配置
BASE_URL = "http://localhost:8000"
TEST_DURATION = 30  # 测试持续时间（秒）
MAX_CONCURRENT_USERS = 10  # 最大并发用户数

def single_user_test(user_id):
    """单个用户的测试流程"""
    session_id = f"perf_test_{user_id}_{uuid.uuid4().hex[:8]}"
    messages = []

    start_time = time.time()
    response_times = []

    try:
        # 步骤1: 点题
        messages.append({"role": "user", "content": f"用户{user_id}的创作主题"})
        start = time.time()
        response = requests.post(f"{BASE_URL}/chat", json={
            "session_id": session_id,
            "messages": messages,
            "preferences": {"writing_style": "balanced", "creativity_level": 0.7}
        }, timeout=30)
        response_time = time.time() - start
        response_times.append(response_time)

        if response.status_code != 200:
            return {"user_id": user_id, "success": False, "error": f"Step1 failed: {response.status_code}"}

        data = response.json()
        messages.append({"role": "assistant", "content": data['ai_message']})

        # 步骤2: 情绪挖掘
        messages.append({"role": "user", "content": "这是一个关于情感的描述，包含了很多细节和感受。"})
        start = time.time()
        response = requests.post(f"{BASE_URL}/chat", json={
            "session_id": session_id,
            "messages": messages,
            "preferences": {"writing_style": "balanced", "creativity_level": 0.7}
        }, timeout=30)
        response_time = time.time() - start
        response_times.append(response_time)

        if response.status_code != 200:
            return {"user_id": user_id, "success": False, "error": f"Step2 failed: {response.status_code}"}

        total_time = time.time() - start_time
        return {
            "user_id": user_id,
            "success": True,
            "total_time": total_time,
            "response_times": response_times,
            "avg_response_time": statistics.mean(response_times)
        }

    except Exception as e:
        return {"user_id": user_id, "success": False, "error": str(e)}

def performance_test():
    """性能测试：测量响应时间和吞吐量"""
    print("=== 性能测试 ===")

    start_time = time.time()
    results = []

    with ThreadPoolExecutor(max_workers=5) as executor:
        # 提交10个并发用户
        future_to_user = {
            executor.submit(single_user_test, i): i
            for i in range(10)
        }

        for future in as_completed(future_to_user):
            result = future.result()
            results.append(result)

    total_time = time.time() - start_time

    # 分析结果
    successful_results = [r for r in results if r["success"]]
    failed_results = [r for r in results if not r["success"]]

    print(f"✅ 成功完成: {len(successful_results)}/{len(results)}")
    print(f"❌ 失败: {len(failed_results)}")

    if successful_results:
        avg_total_time = statistics.mean([r["total_time"] for r in successful_results])
        avg_response_time = statistics.mean([r["avg_response_time"] for r in successful_results])

        print(f"📊 平均总耗时: {avg_total_time:.2f}秒")
        print(f"📊 平均响应时间: {avg_response_time:.2f}秒")
        print(f"📈 吞吐量: {len(successful_results)/total_time:.2f} 请求/秒")

    if failed_results:
        print("❌ 失败详情:")
        for result in failed_results[:3]:  # 只显示前3个错误
            print(f"   用户{result['user_id']}: {result['error']}")

    return len(successful_results) == len(results)

def stress_test():
    """压力测试：高并发场景"""
    print("\n=== 压力测试 ===")

    def make_request():
        try:
            session_id = f"stress_{uuid.uuid4().hex[:8]}"
            response = requests.post(f"{BASE_URL}/chat", json={
                "session_id": session_id,
                "messages": [{"role": "user", "content": "压力测试"}],
                "preferences": {"writing_style": "balanced", "creativity_level": 0.5}
            }, timeout=10)
            return response.status_code == 200
        except:
            return False

    start_time = time.time()
    total_requests = 0
    successful_requests = 0

    # 使用线程池进行高并发请求
    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = []

        # 在30秒内持续发送请求
        while time.time() - start_time < TEST_DURATION:
            future = executor.submit(make_request)
            futures.append(future)
            total_requests += 1

            # 控制请求频率，避免过于激进
            if total_requests % 10 == 0:
                time.sleep(0.1)

        # 等待所有请求完成
        for future in futures:
            try:
                if future.result():
                    successful_requests += 1
            except:
                pass

    test_duration = time.time() - start_time
    success_rate = successful_requests / total_requests if total_requests > 0 else 0
    throughput = successful_requests / test_duration if test_duration > 0 else 0

    print(f"✅ 总请求数: {total_requests}")
    print(f"✅ 成功请求数: {successful_requests}")
    print(f"✅ 成功率: {success_rate:.2%}")
    print(f"📈 吞吐量: {throughput:.2f} 请求/秒")

    return success_rate >= 0.95  # 要求成功率至少95%

def memory_usage_test():
    """内存使用测试"""
    print("\n=== 内存使用测试 ===")

    # 这个测试需要监控系统资源，这里只做简单的长时间运行测试
    session_ids = []

    try:
        # 创建100个会话并保持一段时间
        for i in range(50):
            session_id = f"memory_test_{i}_{uuid.uuid4().hex[:8]}"
            session_ids.append(session_id)

            response = requests.post(f"{BASE_URL}/chat", json={
                "session_id": session_id,
                "messages": [{"role": "user", "content": f"内存测试主题 {i}"}],
                "preferences": {"writing_style": "balanced", "creativity_level": 0.6}
            }, timeout=15)

            if response.status_code != 200:
                print(f"❌ 内存测试失败在会话 {i}: {response.status_code}")
                return False

        print("✅ 成功创建50个会话")

        # 保持会话活跃一段时间
        time.sleep(5)

        # 验证会话仍然可用
        test_session = session_ids[0]
        response = requests.post(f"{BASE_URL}/chat", json={
            "session_id": test_session,
            "messages": [{"role": "user", "content": "继续对话"}],
            "preferences": {"writing_style": "balanced", "creativity_level": 0.6}
        }, timeout=15)

        if response.status_code == 200:
            print("✅ 会话持久性验证通过")
            return True
        else:
            print(f"❌ 会话持久性验证失败: {response.status_code}")
            return False

    except Exception as e:
        print(f"❌ 内存测试异常: {e}")
        return False

def run_performance_suite():
    """运行完整的性能测试套件"""
    print("🚀 开始性能和压力测试...\n")

    tests = [
        ("性能测试", performance_test),
        ("压力测试", stress_test),
        ("内存使用测试", memory_usage_test)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            print(f"🔧 运行 {test_name}...")
            result = test_func()
            results.append((test_name, result))
            print()
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {e}")
            results.append((test_name, False))
            print()

    # 输出总结
    print("📊 性能测试结果总结:")
    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {test_name}: {status}")
        if result:
            passed += 1

    print(f"\n🎯 性能测试总体结果: {passed}/{total} 个测试通过")

    if passed == total:
        print("🎉 所有性能测试通过！系统性能良好。")
        return True
    else:
        print("⚠️  部分性能测试失败，请检查系统配置和资源。")
        return False

if __name__ == "__main__":
    try:
        success = run_performance_suite()
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️  性能测试被用户中断")
        exit(1)
    except Exception as e:
        print(f"\n💥 性能测试过程中发生错误: {e}")
        exit(1)