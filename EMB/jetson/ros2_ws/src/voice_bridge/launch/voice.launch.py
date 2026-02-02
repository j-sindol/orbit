import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    # 패키지의 설치 경로(share)에서 config 파일 찾기
    config = os.path.join(
        get_package_share_directory('voice_bridge'),
        'config',
        'params.yaml'
    )

    return LaunchDescription([
        Node(
            package='voice_bridge',
            executable='wake_word',
            name='wake_word_node',
            parameters=[config],
            output='screen'
        ),
        
        Node(
            package='voice_bridge',
            executable='recorder',
            name='recorder_node',
            parameters=[config],
            output='screen'
        ),
    ])