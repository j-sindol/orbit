from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    stt_pkg_dir = get_package_share_directory("kids_stt_ros")
    ws_pkg_dir = get_package_share_directory("kids_ws_ros")
    tts_pkg_dir = get_package_share_directory("kids_google_tts_ros")

    stt_config = os.path.join(stt_pkg_dir, "config", "jetson_stt_mic.yaml")
    bridge_config = os.path.join(ws_pkg_dir, "config", "jetson_mqtt_bridge.yaml")
    response_config = os.path.join(ws_pkg_dir, "config", "jetson_mqtt_response.yaml")
    tts_config = os.path.join(tts_pkg_dir, "config", "google_tts.yaml")

    return LaunchDescription(
        [
            Node(
                package="kids_stt_ros",
                executable="jetson_stt_node",
                name="jetson_stt_node",
                parameters=[stt_config],
                output="screen",
                emulate_tty=True,
            ),
            Node(
                package="kids_ws_ros",
                executable="jetson_mqtt_bridge_node",
                name="jetson_mqtt_bridge_node",
                parameters=[bridge_config],
                output="screen",
                emulate_tty=True,
            ),
            Node(
                package="kids_ws_ros",
                executable="jetson_mqtt_response_node",
                name="jetson_mqtt_response_node",
                parameters=[response_config],
                output="screen",
                emulate_tty=True,
            ),
            Node(
                package="kids_google_tts_ros",
                executable="google_tts_node",
                name="google_tts_node",
                parameters=[tts_config],
                output="screen",
                emulate_tty=True,
            ),
        ]
    )
