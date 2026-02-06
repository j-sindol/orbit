import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node, LifecycleNode

def generate_launch_description():
    # 1. 패키지 및 설정 파일 경로 사전 정의
    vision_pkg = get_package_share_directory('tracking_vision')
    lidar_pkg = get_package_share_directory('lidar_preprocessor')
    fusion_pkg = get_package_share_directory('sensor_fusion')
    ydlidar_pkg = get_package_share_directory('ydlidar_ros2_driver')
    capture_pkg = get_package_share_directory('robot_vision_uploader')

    vision_config = os.path.join(vision_pkg, 'config', 'vision_config.yaml')
    lidar_config = os.path.join(lidar_pkg, 'config', 'params.yaml')
    ydlidar_config = os.path.join(ydlidar_pkg, 'params', 'ydlidar.yaml')
    fusion_config = os.path.join(fusion_pkg, 'config', 'fusion_params.yaml')
    capture_config = os.path.join(capture_pkg, 'config', 'params.yaml')

    return LaunchDescription([
        # === [1. VISION SYSTEM] ===
        # 시각화 노드는 제외하고 추적에 필요한 핵심 노드
        
        Node(
            package='tracking_vision',
            executable='camera_node',
            name='camera_node',
            output='screen',
            emulate_tty=True
        ),
        
        Node(
            package='tracking_vision',
            executable='tracking_node',
            name='tracking_node',
            parameters=[vision_config],
            output='screen',
            emulate_tty=True
        ),

        # 시각화 노드
        Node(
            package='tracking_vision',
            executable='visualizer_node',
            name='visualizer_node',
            output='screen'
        ),

        # === [2. LiDAR SYSTEM] ===
        # 드라이버, TF 보정, 필터링, 클러스터링을 순차적으로 배치

        LifecycleNode(
            package='ydlidar_ros2_driver',
            executable='ydlidar_ros2_driver_node',
            name='ydlidar_ros2_driver_node',
            output='screen',
            emulate_tty=True,
            parameters=[ydlidar_config],
            namespace='/'
        ),

        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='static_tf_pub_laser',
            arguments=['0', '0', '0', '3.14159', '0', '3.14159', 'base_link', 'laser_frame']
        ),

        Node(
            package='lidar_preprocessor',
            executable='scan_filter_node',
            name='scan_filter_node',
            parameters=[lidar_config]
        ),

        Node(
            package='lidar_preprocessor',
            executable='cluster_node',
            name='cluster_node',
            output='screen'
        ),

        Node(
            package='lidar_preprocessor',
            executable='mqtt_bridge_node',
            name='mqtt_bridge_closer',
            output='screen',
            emulate_tty=True
        ),

        # === [3. SENSOR FUSION & OUTPUT] ===
        # 최종 결과 확인을 위한 시각화와 외부 전송용 MQTT 브릿지

        Node(
            package='sensor_fusion',
            executable='fusion_node',
            name='fusion_node',
            parameters=[fusion_config],
            output='screen'
        ),

        Node(
            package='sensor_fusion',
            executable='mqtt_bridge_node',
            name='mqtt_bridge',
            output='screen',
            emulate_tty=True
        ),

        # === [4. IMAGE_SEND & CAPTURE] ===
        # 카메라 영상 캠처 및 서버 전송
        Node(
            package='robot_vision_uploader',
            executable='capture_node',
            name='capture_node',
            output='screen',
            emulate_tty=True,
            parameters=[capture_config],
        ),

    ])