#!/usr/bin/env python3
import rospy
from std_msgs.msg import String, Int32MultiArray
import os
import sys
import rospkg

rospack = rospkg.RosPack()
package_path = rospack.get_path('ground_station')
sys.path.append(package_path)

src_path = os.path.join(package_path, 'src')
sys.path.append(src_path)

from conversion import screen_to_uav_coord

class NoFlyReceiver:
    def __init__(self):
        rospy.init_node("nofly_receiver")

        self.buffer = bytearray()
        self.pub = rospy.Publisher("/drone/no_fly_zones", Int32MultiArray, queue_size=10)
        rospy.Subscriber("/serial/recv", String, self.recv_callback)

        rospy.loginfo("等待串口屏发送禁飞区数据...")
        rospy.spin()

    def recv_callback(self, msg):
        data = msg.data.encode("latin1")  # 保证能恢复原始二进制
        rospy.loginfo(data)
        self.buffer += data
        rospy.loginfo(f"接收到串口数据: {data.hex(' ')}")  # 打印为十六进制格式 
        while self.buffer and self.buffer[0] != 0x0A:
            self.buffer.pop(0)

        while len(self.buffer) >= 8 and 0xFF in self.buffer:
            idx = self.buffer.index(0xFF)
            packet = self.buffer[:idx+1]
            self.buffer = self.buffer[idx+1:]
            self.process_packet(packet)

    def process_packet(self, data: bytes):
        if len(data) < 8 or data[0] != 0x0A or data[-1] != 0xFF:
            rospy.logwarn("接收到无效帧")
            return

        coords = []
        try:
            for i in range(1, len(data)-1, 2):
                col = data[i]
                row = data[i+1]
                x, y = screen_to_uav_coord(col, row)
                coords.append((x, y))

            flat_list = [v for pair in coords for v in pair]
            msg = Int32MultiArray(data=flat_list)
            self.pub.publish(msg)
            rospy.loginfo(f"发布禁飞坐标: {coords}")
        except Exception as e:
            rospy.logwarn(f"[解析失败] {e}")

if __name__ == "__main__":
    try:
        NoFlyReceiver()
    except rospy.ROSInterruptException:
        pass

