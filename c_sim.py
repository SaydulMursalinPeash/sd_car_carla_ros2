#!/usr/bin/env python3

import rclpy
from rclpy.node import Node

import numpy as np
import sensor_msgs_py.point_cloud2 as pc2
from sensor_msgs.msg import PointCloud2, PointField
from std_msgs.msg import Header

class LidarFeatureClassifier(Node):
    def __init__(self):
        super().__init__('lidar_feature_classifier')

        self.subscription = self.create_subscription(
            PointCloud2,
            '/carla/hero/lidar',
            self.lidar_callback,
            10
        )

        self.publisher = self.create_publisher(PointCloud2, '/classified_points', 10)

        self.planar_thresh = 0.02
        self.edge_thresh = 0.08
        self.window = 10  # Number of neighbors to consider

        self.get_logger().info("Lidar Feature Classifier Node Started")

    def lidar_callback(self, msg: PointCloud2):
        points = np.array(list(pc2.read_points(msg, field_names=("x", "y", "z"), skip_nans=True)))

        # If not enough points, skip
        if len(points) < self.window * 2:
            return

        c_values = self.compute_smoothness(points)
        colored_points = self.classify_and_color(points, c_values)

        colored_msg = self.create_colored_pointcloud2(colored_points, msg.header)
        self.publisher.publish(colored_msg)

    def compute_smoothness(self, points):
        N = len(points)
        c_values = np.zeros(N)

        for i in range(N):
            X_i_struct = points[i]
            X_i = np.array([X_i_struct['x'], X_i_struct['y'], X_i_struct['z']])
            norm_X_i = np.linalg.norm(X_i)

            neighbors = []
            for j in range(i - self.window, i + self.window + 1):
                if j != i and 0 <= j < N:
                    n_struct = points[j]
                    n = np.array([n_struct['x'], n_struct['y'], n_struct['z']])
                    neighbors.append(n)

            if norm_X_i == 0 or len(neighbors) == 0:
                c_values[i] = 0
                continue

            sum_diff = np.sum([X_i - n for n in neighbors], axis=0)
            c = np.linalg.norm(sum_diff) / (len(neighbors) * norm_X_i)
            c_values[i] = c

        return c_values


    def classify_and_color(self, points, c_values):
        colored_points = []

        for i in range(len(points)):
            x, y, z = points[i]
            c = c_values[i]

            if c > self.edge_thresh:
                r, g, b = 255, 0, 0  # Red = Edge
            elif c < self.planar_thresh:
                r, g, b = 0, 255, 0  # Green = Planar
            else:
                r, g, b = 0, 0, 255  # Blue = Unknown

            rgb = (r << 16) | (g << 8) | b
            colored_points.append((x, y, z, rgb))

        return colored_points

    def create_colored_pointcloud2(self, colored_points, header: Header):
        fields = [            PointField(name='x', offset=0, datatype=PointField.FLOAT32, count=1),
            PointField(name='y', offset=4, datatype=PointField.FLOAT32, count=1),
            PointField(name='z', offset=8, datatype=PointField.FLOAT32, count=1),
            PointField(name='rgb', offset=12, datatype=PointField.UINT32, count=1),
        ]



        cloud = pc2.create_cloud(header, fields, colored_points)
        return cloud

def main(args=None):
    rclpy.init(args=args)
    node = LidarFeatureClassifier()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
