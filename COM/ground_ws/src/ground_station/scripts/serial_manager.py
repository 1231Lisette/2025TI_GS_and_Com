#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
串口管理器节点 - 支持多USB端口自动检测
功能：管理串口通信，支持自动检测多个USB设备端口，
     处理Base64编码的中文数据传输
作者：[作者信息]
版本：1.0
"""

import rospy
import serial
import base64
import os
from std_msgs.msg import String

class SerialManager:
    """
    串口管理器类
    
    主要功能：
    1. 自动检测并连接可用的USB串口设备
    2. 支持多个USB端口（/dev/ttyUSB0, /dev/ttyUSB1等）
    3. 处理ROS消息的串口发送和接收
    4. 支持Base64编码的中文数据传输
    5. 定时读取串口数据并发布到ROS话题
    """
    
    def __init__(self):
        """
        初始化串口管理器
        设置串口参数、ROS发布者/订阅者，并启动串口通信
        """
        # 初始化ROS节点
        rospy.init_node("serial_manager")
        
        # 获取串口参数（支持多个端口尝试）
        port_param = rospy.get_param("~port", "/dev/ttyUSB0")  # 默认端口
        baud = rospy.get_param("~baudrate", 115200)  # 波特率
        
        # 定义可能的USB端口列表
        possible_ports = [
            port_param,      # 用户指定的端口
            "/dev/ttyUSB0",  # 常见USB转串口设备
            "/dev/ttyUSB1",  # 第二个USB转串口设备
            "/dev/ttyUSB2",  # 第三个USB转串口设备
            "/dev/ttyACM0",  # Arduino等设备常用端口
            "/dev/ttyACM1"   # 第二个ACM设备
        ]
        
        # 尝试连接串口设备
        self.ser = None
        self.connected_port = None
        
        for port in possible_ports:
            if self.try_connect_port(port, baud):
                self.connected_port = port
                rospy.loginfo(f"成功连接到串口: {port} (波特率: {baud})")
                break
        
        if self.ser is None:
            rospy.logerr(f"无法连接到任何串口设备，尝试的端口: {possible_ports}")
            return
        
        # 设置ROS通信
        # 订阅发送话题：其他节点通过此话题向串口发送数据
        rospy.Subscriber("/serial/send", String, self.send_callback)
        
        # 发布接收话题：将从串口接收到的数据发布到此话题
        self.pub = rospy.Publisher("/serial/recv", String, queue_size=10)
        
        # 设置定时器，定期读取串口数据（20Hz，每50ms读取一次）
        rospy.Timer(rospy.Duration(0.05), self.read_serial)
        
        rospy.loginfo("serial_manager 启动成功")
        
        # 保持节点运行
        rospy.spin()
    
    def try_connect_port(self, port, baud):
        """
        尝试连接指定的串口端口
        
        Args:
            port (str): 串口设备路径（如 "/dev/ttyUSB0"）
            baud (int): 波特率
            
        Returns:
            bool: 连接成功返回True，失败返回False
        """
        try:
            # 检查端口文件是否存在
            if not os.path.exists(port):
                rospy.logdebug(f"端口 {port} 不存在")
                return False
            
            # 尝试打开串口
            test_ser = serial.Serial(port, baud, timeout=0.1)
            
            # 简单测试串口是否可用
            if test_ser.is_open:
                self.ser = test_ser
                rospy.loginfo(f"端口 {port} 连接成功")
                return True
            else:
                rospy.logdebug(f"端口 {port} 打开失败")
                return False
                
        except serial.SerialException as e:
            rospy.logdebug(f"端口 {port} 连接失败: {e}")
            return False
        except Exception as e:
            rospy.logwarn(f"端口 {port} 连接异常: {e}")
            return False
    
    def send_callback(self, msg):
        """
        串口发送回调函数
        处理从ROS话题接收到的发送请求
        
        Args:
            msg (String): 包含要发送数据的ROS消息
                         支持两种格式：
                         1. "ENCODED:base64数据" - Base64编码的数据（支持中文）
                         2. 普通字符串 - 直接发送的ASCII数据
        """
        if self.ser is None or not self.ser.is_open:
            rospy.logwarn("串口未连接，无法发送数据")
            return
            
        try:
            data = msg.data
            
            # 处理Base64编码的数据（主要用于中文显示）
            if data.startswith("ENCODED:"):
                base64_encoded = data[8:]  # 去掉"ENCODED:"前缀
                decoded = base64.b64decode(base64_encoded)  # 解码Base64，得到原始字节
                
                rospy.logdebug(f"发送Base64编码数据: {base64_encoded}")
                rospy.logdebug(f"解码后的字节: {decoded}")
                
                # 直接发送解码后的字节数据（已包含GB2312编码的中文和结束符\xff\xff\xff）
                self.ser.write(decoded)
                
            else:
                # 处理普通ASCII字符串数据
                rospy.logdebug(f"发送普通数据: {data}")
                
                # 使用latin1编码保留原始字节（避免编码转换导致的数据丢失）
                self.ser.write(data.encode('latin1'))
                
        except Exception as e:
            rospy.logwarn(f"串口写入失败: {e}")
            rospy.logwarn(f"失败的数据: {msg.data}")
    
    def read_serial(self, event):
        """
        定时读取串口数据的回调函数
        
        Args:
            event: ROS定时器事件对象（自动传入，不需要使用）
            
        功能：
        1. 检查串口缓冲区是否有待读取的数据
        2. 读取所有可用数据
        3. 将数据发布到ROS话题供其他节点使用
        """
        if self.ser is None or not self.ser.is_open:
            return
            
        try:
            # 检查串口输入缓冲区是否有数据
            if self.ser.in_waiting:
                # 读取所有可用的原始二进制字节
                raw_data = self.ser.read(self.ser.in_waiting)
                
                if raw_data:
                    # 记录接收到的原始数据（用于调试）
                    rospy.loginfo(f"接收到串口数据: {raw_data}")
                    
                    # 将字节数据转换为字符串格式传给其他节点
                    # 使用latin1编码确保不会丢失任何字节信息
                    data_str = raw_data.decode('latin1')
                    
                    # 发布到ROS话题
                    self.pub.publish(String(data_str))
                    
        except Exception as e:
            rospy.logwarn(f"串口读取失败: {e}")
            
            # 如果串口读取失败，尝试重新连接
            self.try_reconnect()
    
    def try_reconnect(self):
        """
        尝试重新连接串口
        当串口连接丢失时调用此方法
        """
        if self.ser:
            try:
                self.ser.close()
            except:
                pass
            self.ser = None
        
        rospy.logwarn(f"尝试重新连接串口: {self.connected_port}")
        
        # 尝试重新连接原端口
        if self.connected_port and self.try_connect_port(self.connected_port, 115200):
            rospy.loginfo(f"串口重连成功: {self.connected_port}")
        else:
            rospy.logerr("串口重连失败")
    
    def __del__(self):
        """
        析构函数，确保串口正确关闭
        """
        if hasattr(self, 'ser') and self.ser and self.ser.is_open:
            try:
                self.ser.close()
                rospy.loginfo("串口已关闭")
            except Exception as e:
                rospy.logwarn(f"关闭串口时出错: {e}")

# 程序入口点
if __name__ == "__main__":
    """
    主程序入口
    创建并启动串口管理器节点
    """
    try:
        SerialManager()
    except rospy.ROSInterruptException:
        rospy.loginfo("串口管理器节点被中断退出")
    except Exception as e:
        rospy.logerr(f"串口管理器启动失败: {e}")
