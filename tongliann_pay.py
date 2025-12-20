import requests
import json
import os
# import time


class RepaymentService:
    """还款服务工具类"""

    def __init__(self, app_id='1'):
        """
        初始化还款服务

        Args:
            base_url: 基础URL地址
            app_id: 应用ID，默认'1'
        """
        self.app_id = app_id
        self.headers = {
            'Content-Type': 'application/json',
            'appId': self.app_id
        }

    def capital_trial(self, env, pay_type, order_id, period=None, verbose=True):
        """
        还款前试算接口

        Args:
            pay_type: 还款类型，0-单期还款，1-提前结清
            order_id: 订单ID
            period: 期数（仅当pay_type=0时需要）
            verbose: 是否打印详细信息

        Returns:
            试算结果字典或None
        """

        calm_base_url = f"http://{env}-calm-gateway-service.juzishuke.com"
        uri = "/calm-repay-provider/repayPlan/capitalTrial"
        url = f"{calm_base_url}{uri}"

        # 构建请求数据
        if pay_type == 1:  # 提前结清
            data = {
                "payType": 1,
                "orderItems": [{"orderId": str(order_id)}]
            }
        elif pay_type == 0:  # 单期还款
            if period is None:
                print("错误：单期还款需要提供period参数！")
                return None
            data = {
                "payType": 0,
                "orderItems": [{
                    "orderId": str(order_id),
                    "period": int(period)
                }]
            }
        else:
            print(f"错误：不支持的payType值: {pay_type}")
            return None

        if verbose:
            print(f"\n还款前试算接口: {url}")
            print(f"还款类型: {pay_type} ({'单期还款' if pay_type == 0 else '提前结清'})")
            print("请求参数:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            print("\n正在发送试算请求...")

        try:
            response = requests.post(url, json=data, headers=self.headers, timeout=30)

            if verbose:
                print("\n" + "=" * 50)
                print(f"状态码: {response.status_code}")
                print("-" * 50)

            # 解析响应
            result = response.json()

            if verbose:
                if result.get("success") and result.get("status") == 0 and result.get("code") == 200:
                    print("还款前试算成功")
                else:
                    print(f"还款前试算失败: {result.get('message')}")
                print("=" * 50)
                print("还款前试算接口响应数据:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
                print("=" * 50)

            return result

        except Exception as e:
            print(f"还款前请求失败: {e}")
            return None

    def create_pay_order(self, env, trial_result, customer_id, application, pay_type,
                         specified_pay_channel, verbose=True):
        """
        预支付接口

        Args:
            trial_result: 试算接口返回的结果
            customer_id: 客户ID
            application: 渠道，默认"shangcheng"
            pay_type: 还款类型，提前结清："preSettle"，单笔还款："repay"
            specified_pay_channel: 支付通道，默认"tonglian"
            trade_name: 默认"学习健身"
            verbose: 是否打印详细信息

        Returns:
            还款前失算结果或None
        """
        pay_base_url = f"http://{env}-pay-api.juzishuke.com"

        data = trial_result.get("data", {})
        resp_list = data.get("respList", [])
        total_amount = data.get("sumAmount")

        if not resp_list:
            print("错误：还款前试算结果中没有还款计划")
            return None

        # 提取还款明细
        detail_list = []

        for resp in resp_list:
            order_id = resp.get("orderId")
            period_list = resp.get("list", [])

            for item in period_list:
                period = item.get("period")
                all_repay = item.get("allRepay")

                # 金额转换为分（接口要求整数）
                amount_in_fen = int(float(all_repay) * 100)

                detail_list.append({
                    "amount": amount_in_fen,
                    "orderId": order_id,
                    "period": str(period),
                    "tradeName": "学习健身"
                })

        if not detail_list:
            print("错误：没有提取到还款明细")
            return None
        paytype = ''
        if pay_type == 1:
            paytype = "preSettle"  # 多笔
        elif pay_type == 0:
            paytype = "repay"  # 单笔

        # 构建预支付接口请求
        uri = "/api/channel/createPayOrder"
        url = f"{pay_base_url}{uri}"

        request_data = {
            "application": application,
            "customerId": customer_id,
            "detailList": detail_list,
            "finalAmount": 0,
            "fromH5url": "DMQB-app-r2",
            "payType": paytype,
            "plusAmount": 0,
            "totalAmount": total_amount,
            "specifiedPayChannel": specified_pay_channel
        }

        if verbose:
            print(f"\n预支付接口: {url}")
            print("请求参数:")
            print(json.dumps(request_data, indent=2, ensure_ascii=False))
            print("\n正在发送预支付请求...")

        try:
            response = requests.post(url, json=request_data, headers=self.headers, timeout=30)

            if verbose:
                print("\n" + "=" * 50)
                print(f"状态码: {response.status_code}")
                print("-" * 50)

            result = response.json()

            if verbose:
                if result.get("code") == "000000":
                    print("预支付成功")
                else:
                    print(f"预支付失败: {result.get('msg')}")
                print("响应数据:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
                print("=" * 50)

            return result

        except Exception as e:
            print(f"预支付失败: {e}")
            return None

    def rapid_pay(self, env, sequence_number, specified_pay_channel,
                  verbose=True):
        """
        调用快速支付接口

        Args:
            sequence_number: 序列号/支付流水号
            specified_pay_channel: 指定支付通道，默认"tonglian"
            coupon_support: 是否支持优惠券，默认True
            pay_channel: 支付渠道，默认"juziPay"
            verbose: 是否打印详细信息

        Returns:
            接口响应结果或None
        """
        # 构建URL
        pay_base_url = f"http://{env}-pay-api.juzishuke.com"
        uri = "/api/channel/rapidPay"
        url = f"{pay_base_url}{uri}"

        # 构建请求数据
        request_data = {
            "couponSupport": True,
            "payChannel": "juziPay",
            "sequenceNumber": str(sequence_number),
            "specifiedPayChannel": specified_pay_channel
        }

        # 支持的支付通道列表（用于验证）
        supported_channels = ["baofu", "tonglian", "yeepay", "jdpay"]

        # 验证支付通道
        if specified_pay_channel not in supported_channels:
            print(f"警告: 指定的支付通道 '{specified_pay_channel}' 暂不支持")
            print(f"支持的支付通道: {supported_channels}")

        if verbose:
            print("=" * 60)
            print(f"接口地址: {url}")
            print("\n请求参数:")
            print(json.dumps(request_data, indent=2, ensure_ascii=False))
            print("\n正在发送请求...")

        try:
            response = requests.post(url, json=request_data, headers=self.headers, timeout=30)

            if verbose:
                print("\n" + "-" * 50)
                print(f"状态码: {response.status_code}")
                print(f"响应时间: {response.elapsed.total_seconds():.2f}秒")
                print("-" * 50)

            # 尝试解析JSON响应
            try:
                result = response.json()

                if verbose:
                    if result.get("code") == "000000":
                        print("支付接口调用成功")
                    else:
                        print(f"支付接口调用失败")

                    print("\n响应数据:")
                    print(json.dumps(result, indent=2, ensure_ascii=False))

            except json.JSONDecodeError:
                print("响应数据 (Text):")

            if verbose:
                print("=" * 60)

            return response

        except Exception as e:
            print(f"支付接口请求失败: {e}")
            return None

    def execute(self, aInput):

        caseNo = aInput['caseNo']
        aParams = {}
        with open(aInput['casePath'], 'r', encoding='utf-8') as f:
            aParams = json.load(f)
        if not aParams:
            print('测试用例{}不存在'.format(caseNo))
            return False
        # 测试数据
        order_id = aParams.get("order_id")
        customer_id = aParams.get("customer_id")
        specified_pay_channel = aParams.get("specified_pay_channel")  # 支付通道:baofu,tonglian,yeepay,jdpay
        application = aParams.get("application")  # 渠道
        pay_type = aParams.get("pay_type")  # 还款类型，0-单期还款，1-提前结清,还款试算接口
        period = aParams.get("period")  # 单笔还款期数
        env = aParams.get("env")

        # 第一步: 还款前试算
        print("第一步: 还款前试算")
        trial_result = None  # 初始化变量
        if pay_type == 0:
            trial_result = self.capital_trial(
                env=env,
                pay_type=pay_type,  # 提前结清
                order_id=order_id,
                period=period,
                verbose=True
            )
        elif pay_type == 1:
            trial_result = self.capital_trial(
                env=env,
                pay_type=pay_type,  # 提前结清
                order_id=order_id,
                verbose=True
            )

        # 第二步: 预支付
        pre_pay_order_result = None  # 初始化变量
        if trial_result and trial_result.get("status") == 0:
            print("\n第二步: 预支付")
            pre_pay_order_result = self.create_pay_order(
                env=env,
                trial_result=trial_result,
                customer_id=customer_id,
                application=application,
                pay_type=pay_type,
                specified_pay_channel=specified_pay_channel,
                verbose=True
            )
        else:
            print(f"还款前试算失败: {trial_result}")

        # 第三步: 支付
        if pre_pay_order_result == None:
            pass
        elif pre_pay_order_result and pre_pay_order_result.get("code") == "000000":
            print("\n第三步: 支付")
            pay_order_result = self.rapid_pay(
                env=env,
                sequence_number=pre_pay_order_result.get("data").get("sequenceNumber"),
                specified_pay_channel=specified_pay_channel,
                verbose=True
            )
        else:
            print(f"预支付失败: {pre_pay_order_result}")

# 使用示例
if __name__ == "__main__":

    # start_time = time.time()
    # # 初始化服务
    # calm_base_url = "http://test2-calm-gateway-service.juzishuke.com"
    # pay_base_url = "http://test2-pay-api.juzishuke.com"
    #
    # # 测试数据
    # order_id = "1766145101936538781"
    # customer_id = "290004009"
    # specified_pay_channel = "tonglian"  # 支付通道:baofu,tonglian,yeepay,jdpay
    # application = "shangcheng"  # 渠道
    # pay_type = 1  # 还款类型，0-单期还款，1-提前结清,还款试算接口
    # period = 1  # 单笔还款期数

    # if pay_type == 1:
    #     print("\n测试用例：提前结清")
    # elif pay_type == 0:
    #     print("\n测试用例：单笔还款")
    # print("-" * 40)

    service = RepaymentService()
    projectPath = os.path.dirname(os.path.dirname(__file__))
    caseDirPath = os.path.join(projectPath, 'api_tool/data')
    print(caseDirPath)
    caseName = 'case_1'
    aInput = {
        'caseNo': 'case_',
        'casePath': f'{caseDirPath}/{caseName}.json'
    }


    # 通联支付通道
    res = service.execute(aInput)
    # end_time = time.time()

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
    # elapsed = end_time - start_time
    # print(f"代码耗时: {elapsed:.6f} 秒")  # 格式化为6位小数