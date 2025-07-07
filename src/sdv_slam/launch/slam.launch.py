#!/usr/bin/env python3
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    rviz_config_dir = os.path.join(
        get_package_share_directory('sdv_slam'),
        'rviz',
        'slam.rviz'
    )

    return LaunchDescription([
        Node(
            package='octomap_server',
            executable='octomap_server_node',
            name='octomap_server',
            parameters=[{
                'frame_id': 'map',
                'base_frame_id': 'hero/lidar',
                'resolution': 0.1,
                'sensor_model/hit': 0.7,
                'sensor_model/miss': 0.4,
                'sensor_model/min': 0.12,
                'sensor_model/max': 0.97,
                'pointcloud_min_z': -2.0,
                'pointcloud_max_z': 5.0,
                'occupancy_min_z': -2.0,
                'occupancy_max_z': 5.0,
                'filter_speckles': True,
                'height_map': False,  # Set to false for 3D mapping
                'publish_free_space': True
            }],
            remappings=[
                ('cloud_in', '/carla/hero/lidar')
            ]
        ),

        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', rviz_config_dir]
        )
    ])