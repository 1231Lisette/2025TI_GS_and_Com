#!/usr/bin/env python3
import rospy
import serial
from std_msgs.msg import Bool

def main():
    rospy.init_node("start_listener")

    port = rospy.get_param("~port", "/dev/ttyUSB0")
    baud = rospy.get_param("~baudrate", 115200)
    ser = serial.Serial(port, baud, timeout=0.1)

    pub = rospy.Publisher("/drone/takeoff", Bool, queue_size=10)

    rospy.loginfo("等待串口屏发送 'start' 指令...")

    triggered = False
    buffer = ""

    rate = rospy.Rate(10)  # 10Hz 检查串口
    while not rospy.is_shutdown():
        if ser.in_waiting:
            try:
                c = ser.read().decode("utf-8")
                buffer += c
                buffer = buffer[-10:]  # 限制缓冲区最大长度

                if "start" in buffer.lower() and not triggered:
                    rospy.loginfo("收到 start 指令，发布 /drone/takeoff")
                    pub.publish(Bool(data=True))
                    triggered = True  # 如果希望可重复触发，把这行注释掉
            except UnicodeDecodeError:
                buffer = ""
        rate.sleep()
if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass

