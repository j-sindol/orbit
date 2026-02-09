from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
from pathlib import Path


def generate_launch_description():
    cfg = (
        Path(get_package_share_directory("kids_google_tts_ros"))
        / "config"
        / "google_tts.yaml"
    )
    return LaunchDescription(
        [
            Node(
                package="kids_google_tts_ros",
                executable="google_tts_node",
                name="google_tts_node",
                parameters=[str(cfg)],
                output="screen",
                emulate_tty=True,
            )
        ]
    )
