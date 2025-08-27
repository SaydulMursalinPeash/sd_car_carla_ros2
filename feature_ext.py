import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2, PointField
import sensor_msgs_py.point_cloud2 as pc2
import numpy as np
import std_msgs.msg

class LidarFeatureExtractor(Node):
    def __init__(self):
        super().__init__('lidar_feature_classifier')
        self.subscription = self.create_subscription(
            PointCloud2,
            '/lidar_points',  # change if needed
            self.lidar_callback,
            10)

        self.edge_pub = self.create_publisher(PointCloud2, '/lidar_edges', 10)
        self.flat_pub = self.create_publisher(PointCloud2, '/lidar_planes', 10)

        self.get_logger().info('✅ Lidar Feature Classifier Node Started')

    def lidar_callback(self, msg):
        # Convert PointCloud2 to numpy array
        points = np.array(list(pc2.read_points(msg, field_names=("x", "y", "z"), skip_nans=True)))
        if points.shape[0] < 5:
            return  # Not enough points

        # Calculate smoothness
        smoothness = []
        for i in range(2, len(points) - 2):
            diff = points[i - 2] + points[i + 2] - 4 * points[i]
            c = np.linalg.norm(diff) ** 2 / (np.linalg.norm(points[i]) + 1e-6)
            smoothness.append((i, c))

        # Sort by curvature
        smoothness.sort(key=lambda x: x[1], reverse=True)
        edge_indices = [i for i, _ in smoothness[:50]]  # sharpest
        flat_indices = [i for i, _ in smoothness[-50:]]  # flattest

        edge_points = points[edge_indices]
        flat_points = points[flat_indices]

        # Publish both with color (as RGB fields)
        edge_cloud = self.create_colored_cloud(edge_points, msg.header, r=255, g=0, b=0)
        flat_cloud = self.create_colored_cloud(flat_points, msg.header, r=0, g=255, b=0)

        self.edge_pub.publish(edge_cloud)
        self.flat_pub.publish(flat_cloud)

    def create_colored_cloud(self, points, header, r=0, g=255, b=0):
        colored_points = []
        for pt in points:
            x, y, z = pt
            rgb = (r << 16) | (g << 8) | b
            rgb_float = np.frombuffer(np.uint32(rgb).tobytes(), dtype=np.float32)[0]
            colored_points.append([x, y, z, rgb_float])

        fields = [
            PointField(name='x', offset=0, datatype=PointField.FLOAT32, count=1),
            PointField(name='y', offset=4, datatype=PointField.FLOAT32, count=1),
            PointField(name='z', offset=8, datatype=PointField.FLOAT32, count=1),
            PointField(name='rgb', offset=12, datatype=PointField.FLOAT32, count=1)
        ]

        return pc2.create_cloud(header, fields, colored_points)


def main():
    rclpy.init()
    node = LidarFeatureExtractor()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
