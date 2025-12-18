import requests
import json


def capitaltrial(url, payType, orderId, period=None):
    """
    测试还款前试算接口

    Args:
        url: 接口地址
        payType: 还款类型，0-单期还款，1-提前结清
        orderId: 订单ID
        period: 期数（仅当payType=0时需要）
    """
    print(f"接口地址: {url}")
    print(f"还款类型: {payType} ({'单期还款' if payType == 0 else '提前结清'})")
    print(f"订单ID: {orderId}")
    if period is not None:
        print(f"期数: {period}")

    headers = {
        'Content-Type': 'application/json',
        'appId': '1'
    }

    # 构建请求数据
    if int(payType) == 1:  # 提前结清
        data = {
            "payType": 1,
            "orderItems": [
                {
                    "orderId": str(orderId)  # 确保是字符串
                }
            ]
        }
    elif int(payType) == 0:  # 单期还款
        if period is None:
            print("错误：单期还款需要提供period参数！")
            return None
        data = {
            "payType": 0,
            "orderItems": [
                {
                    "orderId": str(orderId),
                    "period": int(period)
                }
            ]
        }
    else:
        print(f"错误：不支持的payType值: {payType}")
        return None

    print("请求参数:")
    print(json.dumps(data, indent=2, ensure_ascii=False))

    try:
        print("\n正在发送请求...")
        response = requests.post(url, json=data, headers=headers, timeout=30)

        print("\n" + "=" * 50)
        print(f"状态码: {response.status_code}")
        print(f"请求URL: {url}")
        print("-" * 50)

        # 尝试解析JSON响应
        try:
            result = response.json()
            print("响应数据 (JSON):")
            print(json.dumps(result, indent=2, ensure_ascii=False))
        except json.JSONDecodeError:
            print("响应数据 (Text):")
            print(response.text)
            result = response.text

        print("=" * 50)
        return response

    except requests.exceptions.Timeout:
        print("请求超时！")
        return None
    except requests.exceptions.ConnectionError:
        print("连接失败，请检查URL和网络！")
        return None
    except Exception as e:
        print(f"请求失败: {e}")
        return None


# 使用示例
if __name__ == "__main__":
    # 基础配置
    env = "http://test2-calm-gateway-service.juzishuke.com"
    uri = "/calm-repay-provider/repayPlan/capitalTrial"

    # 拼接URL，接口地址
    url = env.rstrip('/') + '/' + uri.lstrip('/')
    # print(f"接口地址: {url}")

    # 测试用例1：提前结清
    print("测试用例1: 提前结清")
    print("-" * 30)
    capitaltrial(
        url=url,
        payType=1,
        orderId="1757924740468957396",
        period=None  # 提前结清不需要period
    )

    print("\n" + "=" * 60 + "\n")

    # 测试用例2：单期还款
    print("测试用例2: 单期还款")
    print("-" * 30)
    capitaltrial(
        url=url,
        payType=0,
        orderId="1757924740468957396",
        period=1  # 单期还款需要period
    )