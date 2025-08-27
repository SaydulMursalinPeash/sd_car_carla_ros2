#!/usr/bin/env python3

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    # Launch configuration variables
    use_sim_time = LaunchConfiguration('use_sim_time')
    log_level = LaunchConfiguration('log_level')
    
    # Declare launch arguments
    declare_use_sim_time_cmd = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation (Gazebo/CARLA) clock if true')

    declare_log_level_cmd = DeclareLaunchArgument(
        'log_level', 
        default_value='info',
        description='log level')

    # TF2 Static transforms for CARLA coordinate system
    tf_base_link_to_lidar = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='base_link_to_lidar',
        arguments=['0', '0', '2.5', '0', '0', '0', 'hero', 'hero/lidar'],
        parameters=[{'use_sim_time': use_sim_time}]
    )

    tf_base_link_to_camera = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='base_link_to_camera',
        arguments=['2.0', '0', '1.5', '0', '0', '0', 'hero', 'hero/depth_front'],
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # Point Cloud processing - Convert LiDAR to laser scan for SLAM
    pointcloud_to_laserscan = Node(
        package='pointcloud_to_laserscan',
        executable='pointcloud_to_laserscan_node',
        name='pointcloud_to_laserscan',
        remappings=[
            ('cloud_in', '/carla/hero/lidar'),
            ('scan', '/scan')
        ],
        parameters=[{
            'transform_tolerance': 0.01,
            'min_height': -1.5,
            'max_height': 1.0,
            'angle_min': -3.14159,
            'angle_max': 3.14159,
            'angle_increment': 0.0175,  # 1 degree
            'scan_time': 0.1,
            'range_min': 0.5,
            'range_max': 100.0,
            'use_inf': True,
            'inf_epsilon': 1.0,
            'use_sim_time': use_sim_time
        }]
    )

    # Convert depth image to point cloud (optional, for additional mapping data)
    depth_image_proc = Node(
        package='depth_image_proc',
        executable='point_cloud_xyz_node',
        name='depth_to_pointcloud',
        remappings=[
            ('image_rect', '/carla/hero/depth_front/image'),
            ('camera_info', '/carla/hero/depth_front/camera_info'),
            ('points', '/camera/depth/points')
        ],
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # OctoMap Server for 3D mapping
    octomap_server = Node(
        package='octomap_server',
        executable='octomap_server_node',
        name='octomap_server',
        output='screen',
        remappings=[
            ('cloud_in', '/carla/hero/lidar')
        ],
        parameters=[{
            'resolution': 0.1,
            'frame_id': 'map',
            'sensor_model/max_range': 100.0,
            'sensor_model/hit': 0.7,
            'sensor_model/miss': 0.4,
            'sensor_model/min': 0.12,
            'sensor_model/max': 0.97,
            'filter_ground': True,
            'ground_filter/distance': 0.04,
            'ground_filter/angle': 0.15,
            'ground_filter/plane_distance': 0.07,
            'compress_map': True,
            'incremental_2D_projection': True,
            'use_sim_time': use_sim_time
        }]
    )

    # SLAM Toolbox for 2D mapping
    slam_toolbox = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'odom_frame': 'hero',
            'map_frame': 'map',
            'base_frame': 'hero',
            'scan_subscriber_queue_size': 1,
            'scan_publisher_queue_size': 1,
            'map_subscriber_queue_size': 1,
            
            # Map parameters
            'resolution': 0.05,
            'max_laser_range': 100.0,
            'minimum_time_interval': 0.5,
            'transform_timeout': 0.2,
            'tf_buffer_duration': 30.0,
            'stack_size_to_use': 40000000,
            
            # Loop closure
            'enable_interactive_mode': True,
            'use_scan_matching': True,
            'use_scan_barycenter': True,
            'minimum_travel_distance': 0.5,
            'minimum_travel_heading': 0.5,
            'scan_buffer_size': 10,
            'scan_buffer_maximum_scan_distance': 10.0,
            'link_match_minimum_response_fine': 0.1,
            'link_scan_maximum_distance': 1.5,
            'loop_search_maximum_distance': 3.0,
            'do_loop_closing': True,
            'loop_match_minimum_chain_size': 10,
            'loop_match_maximum_variance_coarse': 3.0,
            'loop_match_minimum_response_coarse': 0.35,
            'loop_match_minimum_response_fine': 0.45,
            
            # Correlation parameters
            'correlation_search_space_dimension': 0.5,
            'correlation_search_space_resolution': 0.01,
            'correlation_search_space_smear_deviation': 0.1,
            
            # Loop closure parameters
            'loop_search_space_dimension': 8.0,
            'loop_search_space_resolution': 0.05,
            'loop_search_space_smear_deviation': 0.03,
            
            # Scan matcher
            'distance_variance_penalty': 0.5,
            'angle_variance_penalty': 1.0,
            'fine_search_angle_offset': 0.00349,
            'coarse_search_angle_offset': 0.349,
            'coarse_angle_resolution': 0.0349,
            'minimum_angle_penalty': 0.9,
            'minimum_distance_penalty': 0.5,
            'use_response_expansion': True
        }],
        remappings=[
            ('scan', '/scan'),
            ('odom', '/carla/hero/odometry')
        ]
    )

    # TF2 publisher for odometry
    tf_odom_publisher = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='odom_to_base_link',
        arguments=['0', '0', '0', '0', '0', '0', 'hero', 'hero/base_link'],
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # RViz2 for visualization with mapping configuration
    rviz_config_path = os.path.join(
        get_package_share_directory('slam_toolbox'),
        'rviz',
        'slam_toolbox_default.rviz'
    )
    
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config_path] if os.path.exists(rviz_config_path) else [],
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # Map saver service (to save the map when ready)
    map_saver_server = Node(
        package='nav2_map_server',
        executable='map_saver_server',
        name='map_saver_server',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # Create the launch description and populate
    ld = LaunchDescription()

    # Declare the launch options
    ld.add_action(declare_use_sim_time_cmd)
    ld.add_action(declare_log_level_cmd)

    # Add TF transforms
    ld.add_action(tf_base_link_to_lidar)
    ld.add_action(tf_base_link_to_camera)
    ld.add_action(tf_odom_publisher)

    # Add sensor processing nodes
    ld.add_action(pointcloud_to_laserscan)
    ld.add_action(depth_image_proc)

    # Add mapping nodes
    ld.add_action(slam_toolbox)
    ld.add_action(octomap_server)
    ld.add_action(map_saver_server)

    # Add visualization
    ld.add_action(rviz)

    return ld