#!/usr/bin/env python3
import rospy
from nav_msgs.msg import Path
from std_msgs.msg import String
import os
import sys
import rospkg

rospack = rospkg.RosPack()
package_path = rospack.get_path('ground_station')
sys.path.append(package_path)
src_path = os.path.join(package_path, 'src')
sys.path.append(src_path)

from conversion import uav_to_pixel  # (x,y) → (px,py)

class UAVPathDrawer:
    def __init__(self):
        rospy.init_node("uav_path_drawer")

        self.color = rospy.get_param("~color", 63488)  # 红色
        self.serial_pub = rospy.Publisher("/serial/send", String, queue_size=10)

        rospy.Subscriber("/drone/traj", Path, self.path_callback)
        rospy.loginfo("等待路径数据 /drone/traj ...")
        rospy.spin()

    def path_callback(self, msg):
        poses = msg.poses
        if len(poses) < 2:
            rospy.logwarn("路径点数量不足，无法划线")
            return

        last_px, last_py = None, None

        for pose in poses:
            x = int(round(pose.pose.position.x))
            y = int(round(pose.pose.position.y))

            try:
                px, py = uav_to_pixel(x, y)
            except Exception as e:
                rospy.logwarn(f"坐标转换失败 ({x},{y}): {e}")
                continue

            if last_px is not None:
                cmd = f"line {last_px},{last_py},{px},{py},{self.color}\xff\xff\xff"
                self.serial_pub.publish(String(cmd))
                rospy.loginfo(f"划线: ({last_px},{last_py}) → ({px},{py})")

            last_px, last_py = px, py

if __name__ == "__main__":
    try:
        UAVPathDrawer()
    except rospy.ROSInterruptException:
        pass

