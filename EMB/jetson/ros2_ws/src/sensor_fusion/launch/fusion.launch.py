import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    config = os.path.join(
        get_package_share_directory('sensor_fusion'), 
        'config', 
        'fusion_params.yaml'
    )

    return LaunchDescription([
        Node(
            package='sensor_fusion', 
            executable='fusion_node',
            name='fusion_node',
            parameters=[config], 
            output='screen'
        ),

        Node(
            package='sensor_fusion',
            executable='visualizer_node',
            name='fusion_visualizer',
            parameters=[config],
            output='screen'
        ),

        Node(
            package='sensor_fusion',
            executable='mqtt_bridge_node',
            name='mqtt_bridge_node'
        ),
    ])