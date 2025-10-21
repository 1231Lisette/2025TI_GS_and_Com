#!/usr/bin/env python3
import rospy
import serial
import base64
from std_msgs.msg import String

class SerialManager:
    def __init__(self):
        rospy.init_node("serial_manager")

        port = rospy.get_param("~port", "/dev/ttyUSB0")
        baud = rospy.get_param("~baudrate", 115200)
        self.ser = serial.Serial(port, baud, timeout=0.1)

        rospy.Subscriber("/serial/send", String, self.send_callback)
        self.pub = rospy.Publisher("/serial/recv", String, queue_size=10)

        rospy.Timer(rospy.Duration(0.05), self.read_serial)
        rospy.loginfo("serial_manager 启动成功")
        rospy.spin()

    def send_callback(self, msg):
        try:
            data = msg.data
            if data.startswith("ENCODED:"):
                base64_encoded = data[8:]
                decoded = base64.b64decode(base64_encoded).decode("utf-8")
                self.ser.write(decoded.encode("gb2312") + b'\xff\xff\xff')
            else:
                self.ser.write(data.encode('latin1'))  # 保留原始二进制 
        except Exception as e:
            rospy.logwarn(f"串口写入失败: {e}")

    def read_serial(self, event):
        try:
            if self.ser.in_waiting:
                # 读取原始二进制字节
                raw_data = self.ser.read(self.ser.in_waiting)
                if raw_data:
                    # 转成 latin1 编码字符串传给其他节点（不会丢字节）
                    self.pub.publish(raw_data.decode('latin1'))
        except Exception as e:
            rospy.logwarn(f"串口读取失败: {e}")

if __name__ == "__main__":
    SerialManager()

