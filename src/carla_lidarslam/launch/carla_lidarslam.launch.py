from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import ExecuteProcess

def generate_launch_description():
    return LaunchDescription([
        # CARLA ROS Bridge
        ExecuteProcess(
            cmd=['ros2', 'launch', 'carla_ros_bridge', 'carla_ros_bridge.launch.py'],
            output='screen'
        ),
        # LidarSLAM
        Node(
            package='lidarslam',
            executable='lidarslam',
            name='lidarslam',
            remappings=[('cloud_in', '/carla/hero/lidar')],
            parameters=[{
                'base_frame': 'hero',
                'map_frame': 'map',
                'voxel_leaf_size': 0.5,
                'num_threads': 4,
                'max_iterations': 30,
                'queue_size': 100,  # Increased to avoid queue overflow
                'use_sim_time': True
            }]
        ),
       
    ])