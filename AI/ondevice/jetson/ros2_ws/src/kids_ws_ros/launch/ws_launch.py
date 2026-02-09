from launch import LaunchDescription
from launch_ros.actions import Node
import os
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_dir = get_package_share_directory('kids_ws_ros')
    config_path = os.path.join(pkg_dir, 'config', 'jetson_ws_chat.yaml')

    return LaunchDescription([
        Node(
            package='kids_ws_ros',
            executable='jetson_ws_chat_node',
            name='jetson_ws_chat_node',
            parameters=[config_path],
            output='screen',
            emulate_tty=True,
        ),
    ])
