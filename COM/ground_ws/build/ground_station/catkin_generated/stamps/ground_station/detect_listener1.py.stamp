#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import rospy
import serial
import os
import sys
import rospkg
from std_msgs.msg import Int32, Int32MultiArray

rospack = rospkg.RosPack()
package_path = rospack.get_path('ground_station')
sys.path.append(os.path.join(package_path, 'src'))

from conversion import uav_to_grid_str

class DetectionListenerSplitTopics:
    def __init__(self):
        rospy.init_node("detect_listener")

        # 串口参数
        port = rospy.get_param("~port", "/dev/ttyUSB0")
        baud = rospy.get_param("~baudrate", 115200)
        self.ser = serial.Serial(port, baud, timeout=0.1)

        # 编号→中文名映射
        self.animal_name_cn = ["象", "虎", "狼", "猴", "孔雀"]

        # 数据缓存
        self.current_type = None     # Int
        self.current_number = None   # Int
        self.current_pose = None     # [x, y]

        # 总量记录
        self.total_counts = [0] * 5
        self.total_animals = 0
        self.locations = [[] for _ in range(5)]

        rospy.Subscriber("/animal/type", Int32, self.type_cb)
        rospy.Subscriber("/animal/number", Int32, self.number_cb)
        rospy.Subscriber("/animal/pose", Int32MultiArray, self.pose_cb)

        rospy.loginfo("detect_listener 节点已启动")
        rospy.spin()

    def type_cb(self, msg):
        self.current_type = msg.data
        self.try_process()

    def number_cb(self, msg):
        self.current_number = msg.data
        self.try_process()

    def pose_cb(self, msg):
        if len(msg.data) >= 2:
            self.current_pose = msg.data[:2]
            self.try_process()

    def try_process(self):
        if self.current_type is not None and self.current_number is not None and self.current_pose is not None:
            idx = self.current_type
            count = self.current_number
            x, y = self.current_pose

            if not (0 <= idx < 5):
                rospy.logwarn(f"无效动物编号: {idx}")
                return

            name_cn = self.animal_name_cn[idx]
            grid_code = uav_to_grid_str(x, y)

            #  main 界面更新
            self.send_txt("main.t16", name_cn)
            self.send_txt("main.t17", grid_code)
            self.send_val("main.n0", count)

            #  record 界面更新
            self.total_counts[idx] += count
            self.total_animals += count

            if grid_code not in self.locations[idx] and len(self.locations[idx]) < 5:
                self.locations[idx].append(grid_code)

            self.update_record_ui()

            # 清除缓存（避免重复）
            self.current_type = None
            self.current_number = None
            self.current_pose = None

    def update_record_ui(self):
        for i in range(5):
            self.send_val(f"record.n{i}", self.total_counts[i])
        self.send_val("record.n5", self.total_animals)

        for ani_idx in range(5):
            for pos_idx in range(5):
                val_idx = 6 + ani_idx * 5 + pos_idx
                txt_idx = 6 + ani_idx * 5 + pos_idx
                if pos_idx < len(self.locations[ani_idx]):
                    grid = self.locations[ani_idx][pos_idx]
                    self.send_txt(f"record.t{txt_idx}", grid)
                    self.send_val(f"record.n{val_idx}", self.total_counts[ani_idx])
                else:
                    self.send_txt(f"record.t{txt_idx}", "")
                    self.send_val(f"record.n{val_idx}", 0)

    def send_txt(self, obj: str, text: str):
        try:
            content = f'{obj}.txt="{text}"'
            encoded = base64.b64encode(content.encode('utf-8')).decode('ascii')  # base64 输出为 ascii 安全字符串
            self.serial_pub.publish(String("ENCODED:" + encoded))
        except Exception as e:
            rospy.logwarn(f"[串口指令发送失败 TXT] {e}")
    def send_val(self, obj: str, val: int):
        try:
            cmd = f"{obj}.val={val}\xff\xff\xff"
            self.ser.write(cmd.encode('latin1'))
        except Exception as e:
            rospy.logwarn(f"[串口发送失败] {e}")

if __name__ == "__main__":
    DetectionListenerSplitTopics()

