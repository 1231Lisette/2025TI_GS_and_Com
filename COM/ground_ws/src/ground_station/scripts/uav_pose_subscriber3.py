#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import rospy
from std_msgs.msg import String, Int32MultiArray

# 尝试导入conversion模块，如果失败则使用简单转换函数
try:
    import rospkg
    rospack = rospkg.RosPack()
    package_path = rospack.get_path('ground_station')
    sys.path.append(package_path)
    src_path = os.path.join(package_path, 'src')
    sys.path.append(src_path)
    from conversion import uav_to_pixel
    rospy.loginfo("成功导入conversion模块")
except Exception as e:
    rospy.logwarn(f"无法导入conversion模块: {e}, 使用简单转换函数")
    # 简单的转换函数作为备用
    def uav_to_pixel(x, y):
        # 示例转换，请根据实际情况修改
        px = int(x * 10 + 100)
        py = int(y * 10 + 100)
        return px, py

class UAVPathDrawer:
    """
    UAV路径绘制器类
    功能：
    1. 接收无人机轨迹数据并存储 (Int32MultiArray格式)
    2. 监听串口屏按钮事件 (String格式)
    3. 收到"draw"指令时绘制存储的路径
    4. 收到"clear"指令时清空存储的路径
    """

    def __init__(self):
        """初始化节点和参数"""
        rospy.init_node("uav_path_drawer", log_level=rospy.INFO)

        # 参数设置
        # 默认颜色为红色，其RGB565值为63488
        self.color = rospy.get_param("~color", 63488)
        self.line_width = rospy.get_param("~line_width", 2)  # 线宽

        # 存储路径点的列表 [(px1,py1), (px2,py2), ...]
        self.stored_path_points = []
        rospy.loginfo("UAVPathDrawer节点已启动，等待数据...")

        # 发布器：向串口屏发送绘制指令，指令以字符串形式发送
        self.serial_pub = rospy.Publisher("/serial/send", String, queue_size=10)

        # 订阅器1：接收无人机轨迹数据 (Int32MultiArray格式)
        self.traj_sub = rospy.Subscriber("/drone/traj", Int32MultiArray, self.traj_callback)

        # 订阅器2：接收串口屏按钮事件，这里假设串口屏发送的事件为String
        self.serial_sub = rospy.Subscriber("/serial/recv", String, self.serial_callback)

    def traj_callback(self, msg):
        """
        处理无人机轨迹数据，将点转换为像素坐标并存储
        :param msg: 接收到的Int32MultiArray消息
        """
        rospy.loginfo("接收到新的无人机轨迹数据")
        self.stored_path_points.clear()  # 接收新轨迹时，清空旧轨迹

        # 解析Int32MultiArray数据，每两个数据构成一个(x, y)坐标对
        points_data = msg.data
        if len(points_data) % 2 != 0:
            rospy.logwarn("接收到的轨迹数据长度不是偶数，可能不完整，已忽略最后一个数据。")
        
        for i in range(0, len(points_data), 2):
            x = points_data[i]
            y = points_data[i+1]
            px, py = uav_to_pixel(x, y)
            self.stored_path_points.append((px, py))
        
        rospy.loginfo(f"已存储 {len(self.stored_path_points)} 个轨迹点。")

# ... (你的原有代码，保持不变) ...

    def serial_callback(self, msg):
        """
        处理串口屏发送的指令
        :param msg: 接收到的String消息，包含按钮指令
        """
    # 打印接收到的原始数据，用于调试
        rospy.loginfo(f"接收到串口原始数据: {msg.data}")
    
    # 将"draw"的十六进制值（64 72 61 77）作为目标字节串
        target_bytes = b'draw'
    
    # 将接收到的数据进行处理，去除所有空白字符，然后检查是否包含目标字节串
    # 这比直接比较msg.data == "draw"更鲁棒
        cleaned_bytes = b"".join(msg.data.encode('utf-8').split())
    
        rospy.loginfo(f"处理后的字节串: {cleaned_bytes}")

        if target_bytes in cleaned_bytes.lower():
            rospy.loginfo("成功匹配到'draw'指令，开始绘制路径...")
            self.draw_path()
        elif b'clear' in cleaned_bytes.lower():
            rospy.loginfo("成功匹配到'clear'指令，清空已存储路径。")
            self.stored_path_points.clear()
        else:
            rospy.logwarn(f"收到未知指令，无法匹配: {cleaned_bytes}")

    def draw_path(self):
        """
        遍历存储的轨迹点，向串口屏发送绘制线段的指令
        """
        num_points = len(self.stored_path_points)
        if num_points < 2:
            rospy.logwarn("存储的轨迹点少于两个，无法绘制线段。")
            return

        rospy.loginfo(f"开始绘制包含 {num_points} 个点的路径...")

        # 遍历点列表，每两个相邻点绘制一条线
        for i in range(num_points - 1):
            p1_x, p1_y = self.stored_path_points[i]
            p2_x, p2_y = self.stored_path_points[i+1]

            # 构造串口屏的line指令，使用\xff\xff\xff作为结束符
            command_str = f"line {p1_x},{p1_y},{p2_x},{p2_y},{self.color}\xff\xff\xff"
            # 打印出即将发送的完整指令，这是关键的调试信息
            rospy.loginfo(f"发送指令: {command_str.encode('utf-8')}")
            
            # 发布指令到串口话题
            self.serial_pub.publish(command_str)
            # 添加一个短暂的延时，防止指令发送过快导致串口屏处理不过来
            rospy.sleep(0.06)

        rospy.loginfo("路径绘制完成。")

# ... (你的原有代码，保持不变) ...

if __name__ == "__main__":
    try:
        drawer = UAVPathDrawer()
        rospy.spin()  # 保持节点运行
    except rospy.ROSInterruptException:
        rospy.loginfo("节点已关闭。")
