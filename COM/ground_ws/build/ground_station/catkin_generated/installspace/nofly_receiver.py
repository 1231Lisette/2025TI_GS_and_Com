#!/usr/bin/env python3
import os
import rospy
import serial
from std_msgs.msg import Int32MultiArray
# 首先添加 ROS 包路径（确保能找到我们的模块）
import sys
import rospkg

rospack = rospkg.RosPack()
package_path = rospack.get_path('ground_station')
sys.path.append(package_path)
# 将 src 目录的绝对路径添加到 Python 搜索路径
src_path = os.path.join(package_path, 'src')
sys.path.append(src_path)

# 导入函数（直接从 conversion 模块导入，因为它在 src 目录下）
from conversion import screen_to_uav_coord

def parse_nofly_packet(data: bytes):
    """
    解析帧格式: 0x0a xx xx xx xx xx xx 0xff
    每两个 xx 是一个 (col, row)
    返回：[(x1, y1), (x2, y2), (x3, y3)] in UAV 坐标系
    """
    if len(data) < 8 or data[0] != 0x0A or data[-1] != 0xFF:
        rospy.logwarn("接收到无效帧")
        return []

    coords = []
    for i in range(1, len(data)-1, 2):
        col = data[i]      # A 列 → 横向 A1~A9 → col
        row = data[i+1]    # B 行 → 纵向 B1~B7 → row
        x, y = screen_to_uav_coord(col, row)
        coords.append((x, y))
    return coords

def main():
    rospy.init_node("no_fly_receiver")

    # 串口设置
    port = rospy.get_param("~port", "/dev/ttyUSB0")
    baud = rospy.get_param("~baudrate", 115200)
    ser = serial.Serial(port, baud, timeout=0.1)
    pub = rospy.Publisher("/no_fly_zones", Int32MultiArray, queue_size=10)

    buf = bytearray()

    rate = rospy.Rate(10)
    while not rospy.is_shutdown():
        if ser.in_waiting:
            b = ser.read()
            buf += b

            # 检测是否接收完一帧（简单帧头尾）
            if buf and buf[0] == 0x0A and 0xFF in buf:
                idx = buf.index(0xFF)
                packet = buf[:idx+1]
                buf = buf[idx+1:]  # 清除处理过的数据

                coords = parse_nofly_packet(packet)
                flat_list = [v for pair in coords for v in pair]  # 展平
                msg = Int32MultiArray(data=flat_list)
                pub.publish(msg)
                rospy.loginfo(f"发布禁飞坐标: {coords}")

        rate.sleep()
if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
