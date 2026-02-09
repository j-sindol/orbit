import json
import os
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

import rclpy
from rclpy.node import Node
from rclpy.exceptions import ParameterUninitializedException
from rcl_interfaces.msg import ParameterDescriptor, ParameterType
from std_msgs.msg import Bool, String

try:
    import paho.mqtt.client as mqtt
except Exception:
    mqtt = None


@dataclass
class SessionState:
    session_id: str
    started_at_ts: float
    last_update_ts: float
    texts: list[str]
    meaningful_texts: list[str]


class JetsonMqttBridgeNode(Node):
    def __init__(self) -> None:
        super().__init__("jetson_mqtt_bridge_node")

        self.declare_parameter("env_file", ".env")
        self.declare_parameter("in_topic", "/dialog/user_text")
        self.declare_parameter("device_id", "")

        self.declare_parameter("mqtt_host", "127.0.0.1")
        self.declare_parameter("mqtt_port", 1883)
        self.declare_parameter("mqtt_username", "")
        self.declare_parameter("mqtt_password", "")

        self.declare_parameter("mqtt_topic_template", "orbit/{device_id}/event/conversation")
        self.declare_parameter("mqtt_qos", 1)

        self.declare_parameter("ack_topic", "/dialog/mqtt_conversation_status")

        self.declare_parameter("mqtt_status_topic", "robot/conversation")
        self.declare_parameter("mqtt_presence_qos", 0)
        self.declare_parameter("presence_min_interval_sec", 0.8)
        self.declare_parameter("tts_is_speaking_topic", "/dialog/is_speaking")

        self.declare_parameter("presence_ros_topic", "/dialog/conversation_status")
        self.declare_parameter("enable_mqtt_presence", True)
        self.declare_parameter("enable_ros_presence", True)

        self.declare_parameter("gate_while_tts_speaking", True)
        self.declare_parameter("tts_grace_period_sec", 0.3)

        self.declare_parameter("gate_while_waiting_tts", True)
        self.declare_parameter("waiting_tts_timeout_sec", 20.0)

        self.declare_parameter("session_timeout_sec", 2.0)
        self.declare_parameter("first_message_only", True)
        self.declare_parameter("first_message_only_window_sec", 0.0)
        self.declare_parameter("min_text_len", 2)
        self.declare_parameter(
            "meaningful_keywords",
            [""],
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING_ARRAY),
        )

        self.declare_parameter(
            "intent_keywords",
            [""],
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING_ARRAY),
        )
        self.declare_parameter(
            "question_keywords",
            [""],
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING_ARRAY),
        )
        self.declare_parameter(
            "valid_endings",
            [""],
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING_ARRAY),
        )
        self.declare_parameter("reject_declarative_da_without_intent", True)

        if mqtt is None:
            self.get_logger().error("paho-mqtt is not installed")
            self._mqtt_client = None
        else:
            self._mqtt_client = mqtt.Client()

        self._loaded_env_path: Optional[str] = None

        self._load_env_file()

        self._device_id, device_id_key = self._get_config_str_multi(
            ["DEVICE_ID"], "device_id", default="jetson"
        )
        topic_tmpl, topic_key = self._get_config_str_multi(
            ["MQTT_TOPIC_TEMPLATE"],
            "mqtt_topic_template",
            default="orbit/{device_id}/event/conversation",
        )
        self._topic = str(topic_tmpl).format(device_id=self._device_id)
        self._qos = self._get_config_int("MQTT_QOS", "mqtt_qos", default=1)

        self._mqtt_host, host_key = self._get_config_str_multi(
            ["MQTT_HOST"], "mqtt_host", default="127.0.0.1"
        )
        self._mqtt_port = self._get_config_int("MQTT_PORT", "mqtt_port", default=1883)
        self._mqtt_username, user_key = self._get_config_str_multi(
            ["MQTT_USERNAME", "MQTT_USER"], "mqtt_username", default=""
        )
        self._mqtt_password, pass_key = self._get_config_str_multi(
            ["MQTT_PASSWORD", "MQTT_PASS"], "mqtt_password", default=""
        )

        self._pending_publish: dict[int, tuple[float, int]] = {}

        self._mqtt_status_topic = str(self.get_parameter("mqtt_status_topic").value)
        self._presence_last_ts: dict[str, float] = {}
        self._prev_tts_speaking: bool = False
        self._tts_speaking: bool = False
        self._tts_last_end_ts: float = 0.0

        self._inflight_active: bool = False
        self._inflight_until_ts: float = 0.0
        self._inflight_tts_started: bool = False

        self._lock = threading.RLock()
        self._session: Optional[SessionState] = None
        self._suppress_meaningful_until_ts: float = 0.0

        ack_topic = str(self.get_parameter("ack_topic").value)
        self._ack_pub = self.create_publisher(Bool, ack_topic, 10)

        presence_ros_topic = str(self.get_parameter("presence_ros_topic").value)
        self._presence_ros_pub = self.create_publisher(String, presence_ros_topic, 10)

        in_topic = str(self.get_parameter("in_topic").value)
        self.create_subscription(String, in_topic, self._on_user_text, 10)

        tts_is_speaking_topic = str(self.get_parameter("tts_is_speaking_topic").value)
        self.create_subscription(Bool, tts_is_speaking_topic, self._on_tts_speaking, 10)

        self._timer = self.create_timer(0.2, self._on_timer)

        self._setup_mqtt()

        pwd_mask = "" if not self._mqtt_password else "***"
        env_msg = f"env_file_loaded={self._loaded_env_path}" if self._loaded_env_path else "env_file_loaded=None"
        keys_msg = (
            f"env_keys_used={{device_id:{device_id_key},host:{host_key},topic:{topic_key},user:{user_key},pass:{pass_key}}}"
        )
        self.get_logger().info(
            "MQTT bridge started: "
            f"in_topic={in_topic} "
            f"mqtt={self._mqtt_host}:{self._mqtt_port} "
            f"mqtt_username={self._mqtt_username} mqtt_password={pwd_mask} "
            f"topic={self._topic} qos={self._qos} device_id={self._device_id} {env_msg} {keys_msg}"
        )

        self.get_logger().info(f"mqtt_status_topic={ack_topic}")
        self.get_logger().info(
            f"mqtt_presence_topic={self._mqtt_status_topic} tts_is_speaking_topic={tts_is_speaking_topic}"
        )
        self.get_logger().info(
            f"presence_ros_topic={presence_ros_topic} enable_mqtt_presence={bool(self.get_parameter('enable_mqtt_presence').value)} enable_ros_presence={bool(self.get_parameter('enable_ros_presence').value)}"
        )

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

    def destroy_node(self) -> bool:
        try:
            if self._mqtt_client is not None:
                self._mqtt_client.loop_stop()
                self._mqtt_client.disconnect()
        except Exception:
            pass
        return super().destroy_node()

    def _setup_mqtt(self) -> None:
        if self._mqtt_client is None:
            return

        host = self._mqtt_host
        port = int(self._mqtt_port)
        username = self._mqtt_username
        password = self._mqtt_password

        def _on_connect(client, userdata, flags, rc):
            if rc == 0:
                self.get_logger().info(f"mqtt connected host={host} port={port} rc={rc}")
            else:
                self.get_logger().error(f"mqtt connect refused host={host} port={port} rc={rc}")

        def _on_publish(client, userdata, mid):
            try:
                mid_i = int(mid)
            except Exception:
                mid_i = -1
            meta = self._pending_publish.pop(mid_i, None)
            if meta is None:
                self.get_logger().info(f"mqtt publish ack mid={mid_i}")
                return
            queued_ts, size = meta
            dt_ms = int((time.time() - queued_ts) * 1000.0)
            self.get_logger().info(
                f"mqtt publish ack topic={self._topic} mid={mid_i} bytes={size} latency_ms={dt_ms}"
            )
            try:
                self._ack_pub.publish(Bool(data=True))
            except Exception:
                pass

        try:
            self._mqtt_client.on_connect = _on_connect
        except Exception:
            pass

        try:
            self._mqtt_client.on_publish = _on_publish
        except Exception:
            pass

        if username:
            self._mqtt_client.username_pw_set(username, password)

        try:
            self._mqtt_client.connect(host, port)
            self._mqtt_client.loop_start()
        except Exception as e:
            self.get_logger().error(f"mqtt connect failed: {e}")

    def _utc_iso(self, ts: Optional[float] = None) -> str:
        dt = datetime.fromtimestamp(ts or time.time(), tz=timezone.utc)
        return dt.isoformat().replace("+00:00", "Z")

    def _publish_mqtt(self, payload: dict[str, Any]) -> None:
        self._publish_mqtt_to_topic(self._topic, payload, track_ack=True)

    def _publish_mqtt_to_topic(
        self,
        topic: str,
        payload: dict[str, Any],
        *,
        track_ack: bool,
        qos: Optional[int] = None,
    ) -> None:
        if self._mqtt_client is None:
            return
        try:
            body = json.dumps(payload, ensure_ascii=False)
            qos_i = int(self._qos) if qos is None else int(qos)
            info = self._mqtt_client.publish(
                topic,
                body,
                qos=qos_i,
            )
            try:
                mid = int(getattr(info, "mid", -1))
                rc = int(getattr(info, "rc", -1))
            except Exception:
                mid = -1
                rc = -1

            if track_ack and mid >= 0:
                self._pending_publish[mid] = (time.time(), len(body))

            self.get_logger().info(
                f"mqtt publish queued topic={topic} qos={qos_i} mid={mid} rc={rc} bytes={len(body)}"
            )
        except Exception as e:
            self.get_logger().error(f"mqtt publish failed: {e}")

    def _publish_presence(self, status: str) -> None:
        now = time.time()
        key = str(status)
        min_interval = float(self.get_parameter("presence_min_interval_sec").value)
        last = float(self._presence_last_ts.get(key, 0.0))
        if min_interval > 0.0 and last > 0.0 and (now - last) < min_interval:
            self.get_logger().info(
                f"presence_skip status={key} dt_sec={(now - last):.3f} min_interval_sec={min_interval:.3f}"
            )
            return
        self._presence_last_ts[key] = now
        payload: dict[str, Any] = {"status": key}

        if bool(self.get_parameter("enable_ros_presence").value):
            try:
                self._presence_ros_pub.publish(
                    String(data=json.dumps(payload, ensure_ascii=False))
                )
            except Exception:
                pass

        if bool(self.get_parameter("enable_mqtt_presence").value):
            presence_qos = int(self.get_parameter("mqtt_presence_qos").value)
            self._publish_mqtt_to_topic(
                self._mqtt_status_topic,
                payload,
                track_ack=False,
                qos=presence_qos,
            )

    def _on_tts_speaking(self, msg: Bool) -> None:
        is_speaking = bool(getattr(msg, "data", False))
        self._tts_speaking = is_speaking
        if is_speaking and not self._prev_tts_speaking:
            self._publish_presence("robots")
            with self._lock:
                if self._inflight_active:
                    self._inflight_tts_started = True
        if (not is_speaking) and self._prev_tts_speaking:
            self._tts_last_end_ts = time.time()
            with self._lock:
                if self._inflight_active and self._inflight_tts_started:
                    self._inflight_active = False
                    self._inflight_until_ts = 0.0
                    self._inflight_tts_started = False
        self._prev_tts_speaking = is_speaking

    def _is_meaningful(self, text: str) -> bool:
        t = str(text or "").strip()

        def _get_list_param(name: str) -> list[str]:
            try:
                v = self.get_parameter(name).value
            except ParameterUninitializedException:
                return []
            except Exception:
                return []
            if not isinstance(v, list):
                return []
            out: list[str] = []
            for x in v:
                if isinstance(x, str):
                    xs = x.strip()
                    if xs:
                        out.append(xs)
            return out

        def _has_any_nonempty_str(v: Any) -> bool:
            if not isinstance(v, list):
                return False
            for x in v:
                if isinstance(x, str) and x.strip():
                    return True
            return False

        valid_endings = _get_list_param("valid_endings")
        question_keywords = _get_list_param("question_keywords")
        intent_keywords = _get_list_param("intent_keywords")
        meaningful_keywords = _get_list_param("meaningful_keywords")

        filtering_disabled = not (
            _has_any_nonempty_str(valid_endings)
            or _has_any_nonempty_str(question_keywords)
            or _has_any_nonempty_str(intent_keywords)
            or _has_any_nonempty_str(meaningful_keywords)
        )
        if filtering_disabled:
            return bool(t)

        if len(t) < int(self.get_parameter("min_text_len").value):
            return False

        if "?" in t or "？" in t:
            return True

        endings = tuple([str(x) for x in valid_endings if isinstance(x, str) and str(x).strip()])
        if endings and t.endswith(endings):
            return True

        tl = t.lower()

        def _has_any_keyword(v: Any) -> bool:
            if not isinstance(v, list):
                return False
            for k in v:
                if not isinstance(k, str):
                    continue
                ks = k.strip().lower()
                if ks and ks in tl:
                    return True
            return False

        has_question = _has_any_keyword(question_keywords)
        has_intent = _has_any_keyword(intent_keywords)
        has_meaningful = _has_any_keyword(meaningful_keywords)

        if bool(self.get_parameter("reject_declarative_da_without_intent").value):
            if t.endswith("다") and not (has_question or has_intent):
                return False

        if has_question or has_intent or has_meaningful:
            return True

        return False

    def _emit_event(
        self,
        event: str,
        *,
        session_id: str,
        text: str = "",
        meaningful: Optional[bool] = None,
        aggregated_text: str = "",
        texts: Optional[list[str]] = None,
        meaningful_texts: Optional[list[str]] = None,
    ) -> None:
        payload: dict[str, Any] = {
            "device_id": self._device_id,
            "timestamp": self._utc_iso(),
        }
        if text:
            payload["data"] = {"text": text}
        else:
            return

        with self._lock:
            if bool(self.get_parameter("gate_while_waiting_tts").value):
                win = float(self.get_parameter("waiting_tts_timeout_sec").value)
                if win > 0.0:
                    self._inflight_active = True
                    self._inflight_until_ts = time.time() + win
                    self._inflight_tts_started = False

        self._publish_mqtt(payload)
        self._publish_presence("kids")

    def _ensure_session(self) -> SessionState:
        now = time.time()
        if self._session is None:
            self._session = SessionState(
                session_id=str(uuid.uuid4()),
                started_at_ts=now,
                last_update_ts=now,
                texts=[],
                meaningful_texts=[],
            )
        return self._session

    def _on_user_text(self, msg: String) -> None:
        raw = str(msg.data or "").strip()
        if not raw:
            return

        if bool(self.get_parameter("gate_while_tts_speaking").value):
            now = time.time()
            grace = float(self.get_parameter("tts_grace_period_sec").value)
            in_grace = grace > 0.0 and (now - float(self._tts_last_end_ts)) < grace
            if bool(self._tts_speaking) or in_grace:
                self.get_logger().info(
                    f"tts_gate_drop speaking={bool(self._tts_speaking)} grace_sec={grace:.3f} since_end_sec={(now - float(self._tts_last_end_ts)):.3f}"
                )
                with self._lock:
                    self._session = None
                return

        if bool(self.get_parameter("gate_while_waiting_tts").value):
            now = time.time()
            with self._lock:
                if self._inflight_active and now < float(self._inflight_until_ts):
                    self.get_logger().info(
                        f"inflight_gate_drop remaining_sec={(self._inflight_until_ts - now):.3f}"
                    )
                    self._session = None
                    return
                if self._inflight_active and now >= float(self._inflight_until_ts):
                    self._inflight_active = False
                    self._inflight_until_ts = 0.0
                    self._inflight_tts_started = False

        preview = raw.replace("\n", " ")
        if len(preview) > 120:
            preview = preview[:120] + "..."
        self.get_logger().info(f"ros user_text received bytes={len(raw)} preview={preview}")

        payload: dict[str, Any]
        try:
            obj = json.loads(raw)
            payload = obj if isinstance(obj, dict) else {"text": str(obj)}
        except Exception:
            payload = {"text": raw}

        text = str(payload.get("text") or payload.get("user_text") or "").strip()
        if not text:
            return

        meaningful = self._is_meaningful(text)

        if not meaningful:
            preview_text = text.replace("\n", " ")
            if len(preview_text) > 120:
                preview_text = preview_text[:120] + "..."
            self.get_logger().info(
                f"meaningful_skip text_len={len(text)} preview={preview_text}"
            )
            return

        with self._lock:
            now = time.time()

            if bool(self.get_parameter("first_message_only").value):
                win = float(self.get_parameter("first_message_only_window_sec").value)
                if win <= 0.0:
                    win = float(self.get_parameter("session_timeout_sec").value)

                if now < float(self._suppress_meaningful_until_ts):
                    self.get_logger().info(
                        f"first_only_drop text_len={len(text)} suppress_remaining_sec={(self._suppress_meaningful_until_ts - now):.3f}"
                    )
                    self._session = None
                    return

                self._suppress_meaningful_until_ts = now + win
                self._session = None

                self._emit_event(
                    "text",
                    session_id=str(uuid.uuid4()),
                    text=text,
                    meaningful=meaningful,
                )
                return

            session = self._ensure_session()
            session.last_update_ts = now
            session.texts.append(text)
            if meaningful:
                session.meaningful_texts.append(text)

            self._emit_event(
                "text",
                session_id=session.session_id,
                text=text,
                meaningful=meaningful,
            )

    def _finalize_session_if_needed(self, *, now: float) -> None:
        if self._session is None:
            return

        timeout_sec = float(self.get_parameter("session_timeout_sec").value)
        if now - float(self._session.last_update_ts) < timeout_sec:
            return

        self._session = None

    def _on_timer(self) -> None:
        now = time.time()
        with self._lock:
            self._finalize_session_if_needed(now=now)


def main(args=None):
    rclpy.init(args=args)
    node = JetsonMqttBridgeNode()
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
