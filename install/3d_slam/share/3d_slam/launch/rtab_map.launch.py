from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    return LaunchDescription([
        # RTAB-Map node
        Node(
            package="rtabmap_slam",
            executable="rtabmap",
            name="rtabmap",
            output="screen",
            parameters=[{
                "use_sim_time": True,  # Use simulation time
                "frame_id": "hero",
                "subscribe_scan_cloud": True,
                "subscribe_scan": False,
                "subscribe_odom": True,
                "subscribe_stereo": False,
                "subscribe_rgb": False,
                "subscribe_depth": False,
                "odom_frame_id": "odom",
                "map_frame_id": "map",
                "publish_tf": True,
                "approx_sync": True,
                "wait_for_transform": 0.2,
                "topic_queue_size": 50,
                "sync_queue_size": 50,
                "Grid/Sensor": "0",
                "Grid/RangeMax": "0",
            }],
            remappings=[
                ("scan_cloud", "/carla/hero/lidar"),
                ("odom", "/carla/hero/odometry"),
            ]
        ),
        
        # Odom TF node
        Node(
            package="3d_slam",
            executable="odom_tf",
            name="odom_tf",
            output="screen",
            parameters=[{"use_sim_time": True}]
        ),
    ])