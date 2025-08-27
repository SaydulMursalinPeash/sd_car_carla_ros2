# save as launch/static_tf_launch.py
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([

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
        #  Node(
        #     package="tf2_ros",
        #     executable="static_transform_publisher",
        #     name="odom_to_hero_tf",
        #     arguments=["0", "0", "0", "0", "0", "0", "odom", "hero"],
        #     output="screen"
        # )
    ])


