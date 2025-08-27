# save as launch/static_tf_launch.py
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([

        Node(
            package="topic_tools",
            executable="transform",
            
        )
    ])


