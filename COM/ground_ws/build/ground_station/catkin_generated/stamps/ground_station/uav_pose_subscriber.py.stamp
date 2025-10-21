#!/usr/bin/env python3
import rospy
import serial
from geometry_msgs.msg import Point
import os
# 首先添加 ROS 包路径（确保能找到我们的模块）
import sys
import rospkg

rospack = rospkg.RosPack()
package_path = rospack.get_path('ground_station')
sys.path.append(package_path)
# 将 src 目录的绝对路径添加到 Python 搜索路径
src_path = os.path.join(package_path, 'src')
sys.path.append(src_path)

from conversion import uav_to_pixel  # 你之前写的坐标转换函数

class UAVDrawer:
    def __init__(self):
        rospy.init_node("uav_pose_subscriber")

        # 串口参数
        port = rospy.get_param("~port", "/dev/ttyUSB0")
        baud = rospy.get_param("~baudrate", 115200)
        self.color = rospy.get_param("~color", 63488)

        self.ser = serial.Serial(port, baud, timeout=0.1)
        rospy.loginfo("✅ 串口连接成功，开始监听/uav/pose")

        self.last_pixel = None

        rospy.Subscriber("/uav/pose", Point, self.pose_callback)
        rospy.spin()

    def pose_callback(self, msg):
        try:
            # 只用 x 和 y，必须是整数格子坐标
            x, y = int(msg.x), int(msg.y)

            # 坐标转换：无人机 → 屏幕像素
            px, py = uav_to_pixel(x, y)
            rospy.loginfo(f"📍 UAV坐标({x},{y}) → 屏幕像素({px},{py})")

            if self.last_pixel:
                x1, y1 = self.last_pixel
                x2, y2 = px, py
                cmd = f"line {x1},{y1},{x2},{y2},{self.color}\xff\xff\xff"
                self.ser.write(cmd.encode('latin1'))  # 保证 \xff 正确传输
                rospy.loginfo(f"✏️ 发送划线命令: {cmd.strip()}")

            self.last_pixel = (px, py)

        except Exception as e:
            rospy.logwarn(f"❌ 处理失败: {e}")

if __name__ == "__main__":
    try:
        UAVDrawer()
    except rospy.ROSInterruptException:
        pass

