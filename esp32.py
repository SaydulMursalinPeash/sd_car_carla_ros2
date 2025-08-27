import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2

class ESP32CamNode(Node):
    def __init__(self):
        super().__init__('esp32_cam_node')
        self.publisher_ = self.create_publisher(Image, '/camera/image_raw', 10)
        self.bridge = CvBridge()
        self.cap = cv2.VideoCapture('http://192.168.153.191:81/stream')
        self.timer = self.create_timer(0.02, self.timer_callback)  # 10 fps

    def timer_callback(self):
        ret, frame = self.cap.read()
        if ret:
            msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
            self.publisher_.publish(msg)

def main():
    rclpy.init()
    node = ESP32CamNode()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
