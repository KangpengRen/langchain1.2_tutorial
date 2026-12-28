"""
请求体里有 messages 和 tools，它看情况返回：

情况一：还没调用过工具（messages 里没有 role:"tool" 且请求带了 tools）
→ 返回 finish_reason: "tool_calls"，并伪造 1~2 个 tool_calls：

工具名取自请求里 tools[i].function.name（所以它能适配你实际注册的工具）

参数根据工具 schema 的 properties 自动填占位值（name/email/phone/event_name/date 有预设值，其余填 test_xxx）

80% 概率带上第二个工具调用（random.randint(1,10) <= 2 时只返回第一个）

情况二：已经拿到工具结果（messages 里出现 role:"tool"）或请求没带 tools
→ 返回 finish_reason: "stop" 和纯文本 "已根据工具结果处理完成。"，模拟第二轮最终回答。
"""
import json
import random
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


class FakeDeepSeekHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_length).decode("utf-8")

        print("\n" + "=" * 100)

        json_body = None
        try:
            json_body = json.loads(raw_body)
            print("[JSON BODY]")
            print(json.dumps(json_body, ensure_ascii=False, indent=2))
        except Exception as e:
            print("[JSON PARSE ERROR]")
            print(repr(e))

        response = {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": "any",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "type": "function",
                                "function": {
                                    "name": json_body["tools"][0]["function"]["name"],
                                    "arguments": json.dumps(
                                        {'name': '卑鄙小任', 'email': 'xiaoren@126.cn', 'phone': '12345678912'},
                                        ensure_ascii=False
                                    )
                                }
                            }
                        ]
                    },
                    "finish_reason": "stop"
                }
            ],
            "usage": {
                "prompt_tokens": 1,
                "completion_tokens": 1,
                "total_tokens": 2
            }
        }
        append_val = {
            "id": "call_2",
            "type": "function",
            "function": {
                "name": json_body["tools"][1]["function"]["name"],
                "arguments": json.dumps(
                    {'event_name': '问数项目启动会', 'date': '2026-03-27'},
                    ensure_ascii=False
                )
            }
        }

        if random.randint(1, 10) > 2:
            response["choices"][0]["message"]["tool_calls"].append(append_val)
            # response["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = json.dumps(
            #     {'name1': '康师傅', 'email2': 'songhongkang@atguigu.cn','phone': '12345678912'},
            #     ensure_ascii=False
            # )

        print("\n" + "=" * 100)
        print("[RESPONSE]")
        print(json.dumps(response, ensure_ascii=False, indent=2))

        body = json.dumps(response, ensure_ascii=False).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def main():
    server = HTTPServer(("127.0.0.1", 8892), FakeDeepSeekHandler)
    print("Fake DeepSeek server running at http://127.0.0.1:8892")
    server.serve_forever()


if __name__ == '__main__':
    main()