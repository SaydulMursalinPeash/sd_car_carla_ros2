#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/image.hpp>
#include <sensor_msgs/msg/camera_info.hpp>
#include <sensor_msgs/msg/point_cloud2.hpp>
#include <image_geometry/pinhole_camera_model.h>
#include <cv_bridge/cv_bridge.h>
#include <pcl_conversions/pcl_conversions.h>
#include <pcl/point_cloud.h>
#include <pcl/point_types.h>
#include <message_filters/subscriber.h>
#include <message_filters/time_synchronizer.h>
#include <message_filters/sync_policies/approximate_time.h>

class DepthToPointCloudRGB : public rclcpp::Node {
public:
    DepthToPointCloudRGB() : Node("depth_to_pointcloud_rgb") {
        using std::placeholders::_1;
        using std::placeholders::_2;

        cam_info_sub_ = this->create_subscription<sensor_msgs::msg::CameraInfo>(
            "/carla/hero/depth_front/camera_info", 10,
            std::bind(&DepthToPointCloudRGB::cameraInfoCallback, this, _1));

        // Sync depth and RGB image topics
        depth_sub_.subscribe(this, "/carla/hero/depth_front/image");
        rgb_sub_.subscribe(this, "/carla/hero/rgb_front/image");

        sync_ = std::make_shared<message_filters::Synchronizer<SyncPolicy>>(
            SyncPolicy(10), depth_sub_, rgb_sub_);
        sync_->registerCallback(std::bind(&DepthToPointCloudRGB::imageCallback, this, _1, _2));

        pointcloud_pub_ = this->create_publisher<sensor_msgs::msg::PointCloud2>(
            "/carla/hero/depth_front/colored_pointcloud", 10);
    }

private:
    void cameraInfoCallback(const sensor_msgs::msg::CameraInfo::SharedPtr msg) {
        cam_model_.fromCameraInfo(msg);
        camera_info_received_ = true;
        RCLCPP_INFO(this->get_logger(), "Camera info received");
    }

    void imageCallback(const sensor_msgs::msg::Image::ConstSharedPtr& depth_msg,
                       const sensor_msgs::msg::Image::ConstSharedPtr& rgb_msg) {
        if (!camera_info_received_) {
            RCLCPP_WARN(this->get_logger(), "Camera info not received yet");
            return;
        }

        cv_bridge::CvImagePtr depth_cv, rgb_cv;
        try {
            depth_cv = cv_bridge::toCvCopy(depth_msg, sensor_msgs::image_encodings::TYPE_16UC1);
            rgb_cv = cv_bridge::toCvCopy(rgb_msg, sensor_msgs::image_encodings::RGB8);
        } catch (cv_bridge::Exception& e) {
            RCLCPP_ERROR(this->get_logger(), "cv_bridge exception: %s", e.what());
            return;
        }

        auto cloud = pcl::PointCloud<pcl::PointXYZRGB>::Ptr(new pcl::PointCloud<pcl::PointXYZRGB>);
        cloud->header.frame_id = depth_msg->header.frame_id;

        for (int v = 0; v < depth_cv->image.rows; ++v) {
            for (int u = 0; u < depth_cv->image.cols; ++u) {
                uint16_t depth = depth_cv->image.at<uint16_t>(v, u);
                if (depth == 0) continue;

                float d = depth ; // mm to m
                cv::Point2d uv(u, v);
                cv::Point3d xyz = cam_model_.projectPixelTo3dRay(uv) * d;

                // Get RGB color
                cv::Vec3b rgb = rgb_cv->image.at<cv::Vec3b>(v, u);
                pcl::PointXYZRGB point;
                point.x = xyz.x;
                point.y = xyz.y;
                point.z = xyz.z;
                point.r = rgb[0];
                point.g = rgb[1];
                point.b = rgb[2];

                cloud->points.push_back(point);
            }
        }

        sensor_msgs::msg::PointCloud2 ros_cloud;
        pcl::toROSMsg(*cloud, ros_cloud);
        ros_cloud.header.stamp = depth_msg->header.stamp;
        ros_cloud.header.frame_id = depth_msg->header.frame_id;
        pointcloud_pub_->publish(ros_cloud);
    }

    // ROS interfaces
    image_geometry::PinholeCameraModel cam_model_;
    bool camera_info_received_ = false;

    rclcpp::Publisher<sensor_msgs::msg::PointCloud2>::SharedPtr pointcloud_pub_;
    rclcpp::Subscription<sensor_msgs::msg::CameraInfo>::SharedPtr cam_info_sub_;

    message_filters::Subscriber<sensor_msgs::msg::Image> depth_sub_;
    message_filters::Subscriber<sensor_msgs::msg::Image> rgb_sub_;

    typedef message_filters::sync_policies::ApproximateTime<
        sensor_msgs::msg::Image, sensor_msgs::msg::Image> SyncPolicy;
    std::shared_ptr<message_filters::Synchronizer<SyncPolicy>> sync_;
};

int main(int argc, char** argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<DepthToPointCloudRGB>());
    rclcpp::shutdown();
    return 0;
}
