import os

from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node

from launch import LaunchDescription


def generate_launch_description():
    pkg_dir = get_package_share_directory("kids_stt_ros")
    config_path = os.path.join(pkg_dir, "config", "jetson_stt_mic.yaml")

    return LaunchDescription(
        [
            Node(
                package="kids_stt_ros",
                executable="jetson_stt_node",
                name="jetson_stt_node",
                parameters=[config_path],
                output="screen",
                emulate_tty=True,
            ),
        ]
    )
