import asyncio
import json
import threading
import uuid
from dataclasses import dataclass
from queue import Empty, Queue
from typing import Any, Optional

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

try:
    import websockets as _websockets
except Exception:
    _websockets = None

websockets: Any = _websockets


@dataclass
class WsConfig:
    url: str
    user_id: str


class JetsonWsChatNode(Node):
    def __init__(self) -> None:
        super().__init__("jetson_ws_chat_node")

        self.declare_parameter("ws_url", "ws://127.0.0.1:8000/ws")
        self.declare_parameter("user_id", "jetson")
        self.declare_parameter("in_topic", "/dialog/user_text")
        self.declare_parameter("delta_topic", "/dialog/ai_text_delta")
        self.declare_parameter("done_topic", "/dialog/ai_text_done")
        self.declare_parameter("error_topic", "/dialog/ai_error")

        self._cfg = WsConfig(
            url=str(self.get_parameter("ws_url").value),
            user_id=str(self.get_parameter("user_id").value),
        )

        self._pub_delta = self.create_publisher(
            String, str(self.get_parameter("delta_topic").value), 10
        )
        self._pub_done = self.create_publisher(
            String, str(self.get_parameter("done_topic").value), 10
        )
        self._pub_error = self.create_publisher(
            String, str(self.get_parameter("error_topic").value), 10
        )

        self._send_queue: "Queue[str]" = Queue()
        self._stop_event = threading.Event()

        in_topic = str(self.get_parameter("in_topic").value)
        self.create_subscription(String, in_topic, self._on_user_text, 10)

        if websockets is None:
            self.get_logger().error("websockets is not installed")
            return

        self._thread = threading.Thread(
            target=self._run_ws_thread, daemon=True
        )
        self._thread.start()

        self.get_logger().info(f"WS bridge started: url={self._cfg.url}")

    def destroy_node(self) -> bool:
        self._stop_event.set()
        return super().destroy_node()

    def _on_user_text(self, msg: String) -> None:
        raw = msg.data.strip()

        payload: dict[str, Any]
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                payload = obj
            else:
                payload = {"text": str(obj)}
        except Exception:
            payload = {"text": raw}

        text = str(
            payload.get("text") or payload.get("user_text") or ""
        ).strip()
        if not text:
            return

        request_id = str(payload.get("request_id") or uuid.uuid4())
        user_id = str(payload.get("user_id") or self._cfg.user_id)

        out = {
            "type": "chat.start",
            "request_id": request_id,
            "user_id": user_id,
            "text": text,
        }

        self._send_queue.put(json.dumps(out, ensure_ascii=False))

    def _run_ws_thread(self) -> None:
        try:
            asyncio.run(self._ws_loop())
        except Exception as e:
            self._publish_error("ws_thread", str(e))

    async def _ws_loop(self) -> None:
        assert websockets is not None

        while not self._stop_event.is_set():
            try:
                async with websockets.connect(self._cfg.url) as ws:
                    sender = asyncio.create_task(self._sender(ws))
                    receiver = asyncio.create_task(self._receiver(ws))
                    done, pending = await asyncio.wait(
                        {sender, receiver}, return_when=asyncio.FIRST_EXCEPTION
                    )
                    for t in pending:
                        t.cancel()
                    for t in done:
                        exc = t.exception()
                        if exc is not None:
                            raise exc
            except Exception as e:
                self._publish_error("ws_connect", str(e))
                await asyncio.sleep(1.0)

    async def _sender(self, ws: Any) -> None:
        while not self._stop_event.is_set():
            try:
                item = self._send_queue.get(timeout=0.2)
            except Empty:
                continue

            try:
                await ws.send(item)
            except Exception as e:
                self._publish_error("ws_send", str(e))
                raise

    async def _receiver(self, ws: Any) -> None:
        while not self._stop_event.is_set():
            try:
                raw = await ws.recv()
            except Exception as e:
                self._publish_error("ws_recv", str(e))
                raise

            self._handle_incoming(raw)

    def _handle_incoming(self, raw: object) -> None:
        if not isinstance(raw, str):
            return

        try:
            obj = json.loads(raw)
        except Exception:
            return

        if not isinstance(obj, dict):
            return

        t = str(obj.get("type") or "")
        request_id = str(obj.get("request_id") or "")

        if t == "chat.delta":
            text = str(obj.get("text") or "")
            if text:
                self._publish(self._pub_delta, request_id, text)
            return

        if t == "chat.done":
            full_text = str(obj.get("full_text") or "")
            self._publish(self._pub_done, request_id, full_text)
            return

        if t == "chat.error":
            detail = str(obj.get("detail") or "")
            self._publish_error("chat", detail, request_id=request_id)
            return

    def _publish(self, pub: Any, request_id: str, text: str) -> None:
        msg = String()
        msg.data = json.dumps(
            {"request_id": request_id, "text": text}, ensure_ascii=False
        )
        pub.publish(msg)

    def _publish_error(
        self, stage: str, detail: str, *, request_id: Optional[str] = None
    ) -> None:
        msg = String()
        msg.data = json.dumps(
            {
                "stage": stage,
                "request_id": request_id or "",
                "detail": detail,
            },
            ensure_ascii=False,
        )
        self._pub_error.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = JetsonWsChatNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
