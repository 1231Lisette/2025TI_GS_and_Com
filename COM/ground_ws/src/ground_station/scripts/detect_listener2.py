#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
动物检测监听器节点
功能：监听无人机发布的动物检测数据，统计动物数量和位置信息，
     并通过串口发送到地面站显示设备上进行实时显示
作者：[作者信息]
版本：1.0
"""

import rospy
import os
import sys
import rospkg
from std_msgs.msg import Int32, Int32MultiArray, String
import base64

# 获取ROS包路径并导入自定义转换函数
rospack = rospkg.RosPack()
package_path = rospack.get_path('ground_station')  # 获取ground_station包的路径
sys.path.append(os.path.join(package_path, 'src'))  # 将src目录添加到Python路径
from conversion import uav_to_grid_str  # 导入坐标转换函数，将无人机坐标(x,y)转换为网格编码(如A1, B2等)

class DetectionListenerSplitTopics:
    """
    动物检测监听器类
    
    主要功能：
    1. 监听三个独立的ROS话题：动物类型、数量、位置
    2. 当三个数据都接收到时，进行数据处理和统计
    3. 更新主界面和记录界面的显示信息
    4. 通过串口发送指令到显示设备
    """
    
    def __init__(self):
        """
        初始化检测监听器节点
        设置发布者、订阅者和数据结构
        """
        # 初始化ROS节点
        rospy.init_node("detect_listener")
        
        # 创建串口发布者，用于向显示设备发送指令
        self.serial_pub = rospy.Publisher("/serial/send", String, queue_size=10)
        
        # 动物编号到中文名称的映射字典（1-5对应不同动物）
        self.animal_name_cn = {
            1: "象",    # 大象
            2: "孔雀",  # 孔雀
            3: "猴",    # 猴子
            4: "虎",    # 老虎
            5: "狼"     # 狼
        }
        
        # 缓存当前接收到的数据，用于同步三个话题的数据
        self.current_type = None    # 当前动物类型
        self.current_number = None  # 当前检测到的动物数量
        self.current_pose = None    # 当前动物位置坐标[x, y]
        
        # 统计数据结构
        self.total_counts = [0] * 5        # 每种动物的总计数（索引0-4对应动物编号1-5）
        self.total_animals = 0             # 所有动物的总数量
        self.locations = [[] for _ in range(5)]  # 每种动物的位置列表（最多记录5个位置）
        
        # 订阅三个独立的话题
        rospy.Subscriber("/animal/type", Int32, self.type_cb)      # 动物类型话题
        rospy.Subscriber("/animal/number", Int32, self.number_cb)  # 动物数量话题
        rospy.Subscriber("/animal/pose", Int32MultiArray, self.pose_cb)  # 动物位置话题
        
        rospy.loginfo("detect_listener 已启动，监听 /animal/* 话题")
        
        # 开始监听，保持节点运行
        rospy.spin()
    
    def type_cb(self, msg):
        """
        动物类型话题回调函数
        
        Args:
            msg (Int32): 包含动物类型编号的消息（1-5）
        """
        self.current_type = msg.data
        rospy.logdebug(f"接收到动物类型: {self.current_type}")
        self.try_process()  # 尝试处理完整数据
    
    def number_cb(self, msg):
        """
        动物数量话题回调函数
        
        Args:
            msg (Int32): 包含检测到的动物数量的消息
        """
        self.current_number = msg.data
        rospy.logdebug(f"接收到动物数量: {self.current_number}")
        self.try_process()  # 尝试处理完整数据
    
    def pose_cb(self, msg):
        """
        动物位置话题回调函数
        
        Args:
            msg (Int32MultiArray): 包含动物位置坐标的消息，至少包含[x, y]
        """
        if len(msg.data) >= 2:
            self.current_pose = msg.data[:2]  # 只取前两个元素作为x, y坐标
            rospy.logdebug(f"接收到动物位置: {self.current_pose}")
            self.try_process()  # 尝试处理完整数据
        else:
            rospy.logwarn("位置数据不完整，需要至少包含x, y坐标")
    
    def try_process(self):
        """
        尝试处理完整的动物检测数据
        只有当类型、数量、位置三个数据都接收到时才进行处理
        
        处理流程：
        1. 检查数据完整性
        2. 验证坐标和动物编号的有效性
        3. 更新统计数据
        4. 更新界面显示
        5. 清除缓存数据
        """
        # 检查是否收集到完整的数据
        if self.current_type is not None and self.current_number is not None and self.current_pose is not None:
            
            # 提取数据
            idx = self.current_type      # 动物编号
            count = self.current_number  # 动物数量
            x, y = self.current_pose     # 位置坐标
            
            # 检查坐标有效性：如果是(0,0)则忽略（可能是无效检测）
            if x == 0 and y == 0:
                rospy.loginfo("检测到坐标(0,0)，不更新计数和显示")
                self.clear_cache()
                return
            
            # 检查动物编号有效性
            if not (1 <= idx <= 5):
                rospy.logwarn(f"无效动物编号: {idx}")
                self.clear_cache()
                return
            
            # 获取动物中文名称和网格编码
            name_cn = self.animal_name_cn[idx]
            grid_code = uav_to_grid_str(x, y)  # 将无人机实际坐标(x,y)转换为网格编码（如A1, B2, C5等）
            
            rospy.loginfo(f"处理动物检测数据: {name_cn} x{count} @ {grid_code} ({x}, {y})")
            
            # 更新主界面显示（实时显示当前检测结果）
            self.send_txt("main.t16", name_cn)    # 显示动物名称
            self.send_txt("main.t17", grid_code)  # 显示位置网格编码
            self.send_val("main.n0", count)       # 显示数量
            
            # 更新统计数据
            self.total_counts[idx - 1] += count  # 累加该动物的总数（注意索引从0开始）
            self.total_animals += count          # 累加所有动物的总数
            
            # 记录位置信息（每种动物最多记录5个不同位置）
            if grid_code not in self.locations[idx - 1] and len(self.locations[idx - 1]) < 5:
                self.locations[idx - 1].append(grid_code)
            
            # 更新记录界面显示
            self.update_record_ui()
            
            # 清除缓存，准备接收下一组数据
            self.clear_cache()
    
    def clear_cache(self):
        """
        清除当前缓存的数据
        用于重置状态，准备接收下一组完整的检测数据
        """
        self.current_type = None
        self.current_number = None
        self.current_pose = None
    
    def update_record_ui(self):
        """
        更新记录界面的显示内容
        
        界面布局说明（根据实际record页面布局）：
        - record.n0: 象的总数量
        - record.n1: 孔雀的总数量  
        - record.n2: 猴的总数量
        - record.n3: 虎的总数量
        - record.n4: 狼的总数量
        - record.n5: 所有动物的总数量
        
        位置信息控件映射：
        - record.n6-n10 + t6-t10: 大象的位置和数量
        - record.n11-n15 + t11-t15: 孔雀的位置和数量  
        - record.n16-n20 + t16-t20: 猴的位置和数量
        - record.n21-n25 + t21-t25: 虎的位置和数量
        - record.n26-n30 + t26-t30: 狼的位置和数量
        
        **注意**：如果串口返回 1a ff ff ff，说明发送了无效的控件名称
        """
        
        # 更新每种动物的总计数（n0-n4）
        rospy.loginfo("开始更新record界面...")
        for i in range(5):
            control_name = f"record.n{i}"
            rospy.loginfo(f"更新控件 {control_name} = {self.total_counts[i]}")
            self.send_val(control_name, self.total_counts[i])
        
        # 更新所有动物的总计数（n5）
        rospy.loginfo(f"更新控件 record.n5 = {self.total_animals}")
        self.send_val("record.n5", self.total_animals)
        
        # 位置信息控件的起始索引映射（按界面布局顺序：象、孔雀、猴、虎、狼）
        # 动物编号 -> (起始控件索引, 动物名称, 在界面中的顺序)
        animal_control_mapping = {
            1: (6, "象", 0),      # 大象: n6-n10, t6-t10，在位置信息中排第0位
            2: (11, "孔雀", 1),   # 孔雀: n11-n15, t11-t15，在位置信息中排第1位
            3: (16, "猴", 2),     # 猴: n16-n20, t16-t20，在位置信息中排第2位
            4: (21, "虎", 3),     # 虎: n21-n25, t21-t25，在位置信息中排第3位
            5: (26, "狼", 4)      # 狼: n26-n30, t26-t30，在位置信息中排第4位
        }
        
        # 更新位置信息显示
        for animal_id, (start_idx, animal_name, _) in animal_control_mapping.items():
            ani_idx = animal_id - 1  # 转换为数组索引(0-4)
            rospy.loginfo(f"更新动物 {animal_name} (编号{animal_id}) 的位置信息，控件起始索引: {start_idx}")
            
            # 每种动物有5个位置控件
            for pos_idx in range(5):
                val_idx = start_idx + pos_idx  # 数值控件索引
                txt_idx = start_idx + pos_idx  # 文本控件索引
                
                val_control_name = f"record.n{val_idx}"
                txt_control_name = f"record.t{txt_idx}"
                
                # 如果该动物在该位置有记录
                if pos_idx < len(self.locations[ani_idx]):
                    grid = self.locations[ani_idx][pos_idx]  # 获取网格编码
                    rospy.loginfo(f"  位置{pos_idx}: {txt_control_name} = '{grid}', {val_control_name} = {self.total_counts[ani_idx]}")
                    self.send_txt(txt_control_name, grid)  # 显示该位置的网格编码
                    self.send_val(val_control_name, self.total_counts[ani_idx])  # 显示该动物的总数
                else:
                    # 如果该位置没有记录，清空显示
                    rospy.loginfo(f"  位置{pos_idx}: {txt_control_name} = '', {val_control_name} = 0 (清空)")
                    self.send_txt(txt_control_name, "")
                    self.send_val(val_control_name, 0)
        
        rospy.loginfo("record界面更新完成")
    
    def send_txt(self, obj: str, text: str):
        """
        向显示设备发送文本显示指令
        
        Args:
            obj (str): 显示对象名称（如"main.t16"）
            text (str): 要显示的文本内容
            
        实现细节：
        1. 先发送清空指令，避免显示残影
        2. 再发送显示内容指令
        3. 使用GB2312编码以支持中文显示
        4. 使用Base64编码传输，避免编码问题
        """
        try:
            # 分两步：先清空再显示，避免缓存或残影问题
            commands = [
                f'{obj}.txt=""',        # 清空文本
                f'{obj}.txt="{text}"'   # 设置新文本
            ]
            
            for cmd in commands:
                # 编码为GB2312（支持中文）并添加结束符
                encoded = cmd.encode("gb2312") + b'\xff\xff\xff'
                
                # Base64编码，便于传输
                b64 = base64.b64encode(encoded).decode("ascii")
                
                # 添加标识前缀
                wrapped = f"ENCODED:{b64}"
                
                # 通过ROS话题发送
                self.serial_pub.publish(String(wrapped))
                
        except Exception as e:
            rospy.logwarn(f"[串口指令发送失败 TXT] 对象:{obj}, 文本:{text}, 错误:{e}")
    
    def send_val(self, obj: str, val: int):
        """
        向显示设备发送数值显示指令
        
        Args:
            obj (str): 显示对象名称（如"main.n0"）
            val (int): 要显示的数值
            
        实现细节：
        数值指令相对简单，直接发送ASCII指令即可
        """
        try:
            # 构造数值设置指令
            cmd = f"{obj}.val={val}\xff\xff\xff"
            
            # 直接发送ASCII指令
            self.serial_pub.publish(String(cmd))
            
        except Exception as e:
            rospy.logwarn(f"[串口指令发送失败 VAL] 对象:{obj}, 数值:{val}, 错误:{e}")

# 程序入口点
if __name__ == "__main__":
    """
    主程序入口
    创建并启动动物检测监听器节点
    """
    try:
        DetectionListenerSplitTopics()
    except rospy.ROSInterruptException:
        rospy.loginfo("节点被中断退出")
    except Exception as e:
        rospy.logerr(f"节点启动失败: {e}")
