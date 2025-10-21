#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import rospy
import serial
import json
from std_msgs.msg import String
import os
import sys
import rospkg

rospack = rospkg.RosPack()
package_path = rospack.get_path('ground_station')
sys.path.append(package_path)
src_path = os.path.join(package_path, 'src')
sys.path.append(src_path)

from conversion import uav_to_grid_str

class DetectionListener:
    def __init__(self):
        rospy.init_node("detect_listener")

        port = rospy.get_param("~port", "/dev/ttyUSB0")
        baud = rospy.get_param("~baudrate", 115200)
        self.ser = serial.Serial(port, baud, timeout=0.1)

        self.animal_name_cn = {
            "elephant": "象",
            "tiger": "虎",
            "wolf": "狼",
            "monkey": "猴",
            "peacock": "孔雀"
        }

        self.animal_map = {
            "elephant": 0,
            "tiger": 1,
            "wolf": 2,
            "monkey": 3,
            "peacock": 4
        }

        self.total_counts = [0] * 5     # n0–n4
        self.total_animals = 0          # n5
        self.locations = [[] for _ in range(5)]        # 每种最多 5 个格子
        self.location_counts = [[] for _ in range(5)]  # 每个格子的对应数量

        rospy.Subscriber("/uav/detections", String, self.callback)
        rospy.loginfo(" detect_listener 节点已启动")
        rospy.spin()

    def callback(self, msg):
        try:
            data = json.loads(msg.data)
            name_en = data['animal'].lower()
            count = int(data['count'])
            x = int(data['x'])
            y = int(data['y'])

            if name_en not in self.animal_map:
                rospy.logwarn(f"未知动物类型: {name_en}")
                return

            idx = self.animal_map[name_en]
            name_cn = self.animal_name_cn[name_en]
            grid_code = uav_to_grid_str(x, y)

            # 更新总数
            self.total_counts[idx] += count
            self.total_animals += count

            # 主界面更新
            self.send_txt("main.t16", name_cn)
            self.send_txt("main.t17", grid_code)
            self.send_val("main.n0", count)

            # 添加记录
            if grid_code not in self.locations[idx] and len(self.locations[idx]) < 5:
                self.locations[idx].append(grid_code)
                self.location_counts[idx].append(count)

            self.update_record_ui()

        except Exception as e:
            rospy.logwarn(f"[解析失败] {e}")

    def update_record_ui(self):
        # 更新 n0–n4
        for i in range(5):
            self.send_val(f"record.n{i}", self.total_counts[i])

        # 更新 n5 总数
        self.send_val("record.n5", self.total_animals)

        # 更新 n6–n30 与 t6–t30
        for ani_idx in range(5):
            for pos_idx in range(5):
                val_idx = 6 + ani_idx * 5 + pos_idx
                txt_idx = 6 + ani_idx * 5 + pos_idx
                if pos_idx < len(self.locations[ani_idx]):
                    grid = self.locations[ani_idx][pos_idx]
                    count = self.location_counts[ani_idx][pos_idx]
                    self.send_txt(f"record.t{txt_idx}", grid)
                    self.send_val(f"record.n{val_idx}", count)
                else:
                    self.send_txt(f"record.t{txt_idx}", "")
                    self.send_val(f"record.n{val_idx}", 0)

    def send_txt(self, obj: str, text: str):
        try:
            # 先清空再赋值，避免乱码
            empty = f'{obj}.txt=""'.encode('gb2312')
            self.ser.write(empty + b'\xff\xff\xff')

            content = f'{obj}.txt="{text}"'.encode('gb2312')
            self.ser.write(content + b'\xff\xff\xff')
        except Exception as e:
            rospy.logwarn(f"[串口发送文本失败] {e}")

    def send_val(self, obj: str, val: int):
        try:
            cmd = f"{obj}.val={val}\xff\xff\xff"
            self.ser.write(cmd.encode('latin1'))
        except Exception as e:
            rospy.logwarn(f"[串口发送数值失败] {e}")

if __name__ == "__main__":
    DetectionListener()

