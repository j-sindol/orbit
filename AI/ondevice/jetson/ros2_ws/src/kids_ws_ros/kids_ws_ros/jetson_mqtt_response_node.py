import json
import os
from datetime import datetime, timezone
from typing import Any, Optional

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

try:
    import paho.mqtt.client as mqtt
except Exception:
    mqtt = None


class JetsonMqttResponseNode(Node):
    def __init__(self) -> None:
        super().__init__("jetson_mqtt_response_node")

        self.declare_parameter("env_file", ".env")
        self.declare_parameter("device_id", "")

        self.declare_parameter("mqtt_host", "127.0.0.1")
        self.declare_parameter("mqtt_port", 1883)
        self.declare_parameter("mqtt_username", "")
        self.declare_parameter("mqtt_password", "")

        self.declare_parameter(
            "mqtt_response_topic_template", "orbit/{device_id}/event/response"
        )
        self.declare_parameter("mqtt_qos", 1)

        self.declare_parameter("out_topic", "/dialog/ai_text")

        self._loaded_env_path: Optional[str] = None
        self._load_env_file()

        self._device_id = self._get_config_str("DEVICE_ID", "device_id", default="jetson")
        host = self._get_config_str("MQTT_HOST", "mqtt_host", default="127.0.0.1")
        port = self._get_config_int("MQTT_PORT", "mqtt_port", default=1883)
        username = self._get_config_str_multi(
            ["MQTT_USERNAME", "MQTT_USER"], "mqtt_username", default=""
        )[0]
        password = self._get_config_str_multi(
            ["MQTT_PASSWORD", "MQTT_PASS"], "mqtt_password", default=""
        )[0]

        topic_tmpl = self._get_config_str_multi(
            ["MQTT_RESPONSE_TOPIC_TEMPLATE"],
            "mqtt_response_topic_template",
            default="orbit/{device_id}/event/response",
        )[0]
        self._topic = str(topic_tmpl).format(device_id=self._device_id)
        self._qos = self._get_config_int("MQTT_QOS", "mqtt_qos", default=1)

        out_topic = str(self.get_parameter("out_topic").value)
        self._pub = self.create_publisher(String, out_topic, 10)

        if mqtt is None:
            self.get_logger().error("paho-mqtt is not installed")
            self._mqtt_client = None
        else:
            self._mqtt_client = mqtt.Client()

        if self._mqtt_client is not None:
            self._mqtt_client.on_connect = self._on_connect
            self._mqtt_client.on_message = self._on_message
            if username:
                self._mqtt_client.username_pw_set(username, password)
            try:
                self._mqtt_client.connect(host, int(port))
                self._mqtt_client.loop_start()
            except Exception as e:
                self.get_logger().error(f"mqtt connect failed: {e}")

        pwd_mask = "" if not password else "***"
        env_msg = (
            f"env_file_loaded={self._loaded_env_path}"
            if self._loaded_env_path
            else "env_file_loaded=None"
        )
        self.get_logger().info(
            f"MQTT response node started: mqtt={host}:{port} mqtt_username={username} mqtt_password={pwd_mask} topic={self._topic} qos={self._qos} out_topic={out_topic} device_id={self._device_id} {env_msg}"
        )

    def destroy_node(self) -> bool:
        try:
            if self._mqtt_client is not None:
                self._mqtt_client.loop_stop()
                self._mqtt_client.disconnect()
        except Exception:
            pass
        return super().destroy_node()

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            try:
                client.subscribe(self._topic, qos=self._qos)
                self.get_logger().info(
                    f"mqtt subscribed topic={self._topic} qos={self._qos}"
                )
            except Exception as e:
                self.get_logger().error(f"mqtt subscribe failed: {e}")
        else:
            self.get_logger().error(f"mqtt connect refused rc={rc}")

    def _on_message(self, client, userdata, msg):
        try:
            raw = msg.payload.decode("utf-8", errors="replace")
        except Exception:
            raw = str(msg.payload)

        preview = raw.replace("\n", " ")
        if len(preview) > 200:
            preview = preview[:200] + "..."

        try:
            obj = json.loads(raw)
            payload = obj if isinstance(obj, dict) else {"text": str(obj)}
        except Exception:
            payload = {"text": raw}

        def _dig(d: Any, path: list[str]) -> Optional[Any]:
            cur = d
            for k in path:
                if not isinstance(cur, dict):
                    return None
                if k not in cur:
                    return None
                cur = cur.get(k)
            return cur

        candidates: list[tuple[str, Any]] = [
            ("text", payload.get("text")),
            ("ai_text", payload.get("ai_text")),
            ("result.ai_text", _dig(payload, ["result", "ai_text"])),
            ("payload.text", _dig(payload, ["payload", "text"])),
            ("payload.ai_text", _dig(payload, ["payload", "ai_text"])),
            ("payload.data.text", _dig(payload, ["payload", "data", "text"])),
            ("payload.data.ai_text", _dig(payload, ["payload", "data", "ai_text"])),
            ("data.text", _dig(payload, ["data", "text"])),
            ("data.ai_text", _dig(payload, ["data", "ai_text"])),
        ]

        picked_key: Optional[str] = None
        text: str = ""
        for k, v in candidates:
            if isinstance(v, str) and v.strip():
                picked_key = k
                text = v.strip()
                break
        if not text:
            self.get_logger().info(
                f"mqtt response received but empty text topic={getattr(msg, 'topic', '')} bytes={len(raw)} preview={preview}"
            )
            return

        self.get_logger().info(
            f"mqtt response received text_len={len(text)} field={picked_key or 'unknown'} topic={getattr(msg, 'topic', '')}"
        )
        self.get_logger().info(f"ros publish ai_text topic={str(self.get_parameter('out_topic').value)} text_len={len(text)}")
        self._pub.publish(String(data=text))

    def _load_env_file(self) -> None:
        env_path = str(self.get_parameter("env_file").value or ".env").strip()
        if not env_path:
            return

        candidates = []
        if os.path.isabs(env_path):
            candidates.append(env_path)
        else:
            candidates.append(os.path.join(os.getcwd(), env_path))
            candidates.append(os.path.join(os.path.expanduser("~"), env_path))

        chosen = None
        for p in candidates:
            if os.path.exists(p):
                chosen = p
                break
        if chosen is None:
            return

        self._loaded_env_path = chosen

        try:
            with open(chosen, "r", encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith("#"):
                        continue
                    if "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if not k:
                        continue
                    os.environ.setdefault(k, v)
        except Exception as e:
            self.get_logger().error(f"failed to load env_file={chosen}: {e}")

    def _get_config_str(self, env_key: str, param_key: str, *, default: str = "") -> str:
        v = str(os.getenv(env_key, "") or "").strip()
        if v:
            return v
        pv = self.get_parameter(param_key).value
        return str(pv or default).strip()

    def _get_config_str_multi(
        self, env_keys: list[str], param_key: str, *, default: str = ""
    ) -> tuple[str, Optional[str]]:
        for k in env_keys:
            v = str(os.getenv(k, "") or "").strip()
            if v:
                return v, k
        pv = self.get_parameter(param_key).value
        s = str(pv or default).strip()
        return s, None

    def _get_config_int(self, env_key: str, param_key: str, *, default: int) -> int:
        ev = str(os.getenv(env_key, "") or "").strip()
        if ev:
            try:
                return int(ev)
            except Exception:
                pass
        try:
            return int(self.get_parameter(param_key).value)
        except Exception:
            return int(default)


def main(args=None):
    rclpy.init(args=args)
    node = JetsonMqttResponseNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        try:
            rclpy.shutdown()
        except Exception:
            pass
