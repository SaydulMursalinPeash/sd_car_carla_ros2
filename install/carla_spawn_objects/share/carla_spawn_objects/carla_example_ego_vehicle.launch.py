import os

import launch
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node

def generate_launch_description():
    ld = launch.LaunchDescription([
        # hero/depth_front
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_depth_front',
            arguments=['2.0', '0.0', '2.0', '-0.5', '0.5', '-0.5', '0.5', 'hero', 'hero/depth_front']
        ),

        # hero/dvs_front
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_dvs_front',
            arguments=['2.0', '0.0', '2.0', '-0.5', '0.5', '-0.5', '0.5', 'hero', 'hero/dvs_front']
        ),

        # hero/gnss
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_gnss',
            arguments=['1.0', '0.0', '2.0', '0.0', '0.0', '0.0', '1.0', 'hero', 'hero/gnss']
        ),

        # hero/imu
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_imu',
            arguments=['2.0', '0.0', '2.0', '0.0', '0.0', '0.0', '1.0', 'hero', 'hero/imu']
        ),

        

        # hero/rgb_front
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_rgb_front',
            arguments=['2.0', '0.0', '2.0', '-0.5', '0.5', '-0.5', '0.5', 'hero', 'hero/rgb_front']
        ),

        # hero/rgb_view
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_rgb_view',
            arguments=['-4.5', '0.0', '2.8', '-0.5792279653395692', '0.5792279653395693', '-0.40557978767263897', '0.4055797876726389', 'hero', 'hero/rgb_view']
        ),

        # hero/lidar
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_lidar',
            arguments=['0.0', '0.0', '2.4', '0.0', '0.0', '0.0', '1.0', 'hero', 'hero/lidar']
        ),

        # hero/semantic_lidar
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_semantic_lidar',
            arguments=['0.0', '0.0', '2.4', '0.0', '0.0', '0.0', '1.0', 'hero', 'hero/semantic_lidar']
        ),

        # hero/radar_front
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_radar_front',
            arguments=['2.0', '0.0', '2.0', '0.0', '0.0', '0.0', '1.0', 'hero', 'hero/radar_front']
        ),

        # hero/semantic_segmentation_front
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='hero_semantic_seg_front',
            arguments=['2.0', '0.0', '2.0', '-0.5', '0.5', '-0.5', '0.5', 'hero', 'hero/semantic_segmentation_front']
        ),
        launch.actions.DeclareLaunchArgument(
            name='objects_definition_file',
            default_value=get_package_share_directory(
                'carla_spawn_objects') + '/config/objects.json'
        ),
        launch.actions.DeclareLaunchArgument(
            name='role_name',
            default_value='hero'
        ),
        launch.actions.DeclareLaunchArgument(
            name='spawn_point_ego_vehicle',
            default_value='None'
        ),
        launch.actions.DeclareLaunchArgument(
            name='spawn_sensors_only',
            default_value='False'
        ),
        launch.actions.DeclareLaunchArgument(
            name='control_id',
            default_value='control'
        ),
        launch.actions.IncludeLaunchDescription(
            launch.launch_description_sources.PythonLaunchDescriptionSource(
                os.path.join(get_package_share_directory(
                    'carla_spawn_objects'), 'carla_spawn_objects.launch.py')
            ),
            launch_arguments={
                'objects_definition_file': launch.substitutions.LaunchConfiguration('objects_definition_file'),
                'spawn_point_ego_vehicle': launch.substitutions.LaunchConfiguration('spawn_point_ego_vehicle'),
                'spawn_sensors_only': launch.substitutions.LaunchConfiguration('spawn_sensors_only')
            }.items()
        ),
        launch.actions.IncludeLaunchDescription(
            launch.launch_description_sources.PythonLaunchDescriptionSource(
                os.path.join(get_package_share_directory(
                    'carla_spawn_objects'), 'set_initial_pose.launch.py')
            ),
            launch_arguments={
                'role_name': launch.substitutions.LaunchConfiguration('role_name'),
                'control_id': launch.substitutions.LaunchConfiguration('control_id')
            }.items()
        )
    ])
    return ld


if __name__ == '__main__':
    generate_launch_description()
