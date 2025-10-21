#!/usr/bin/env python3
import rospy
from std_msgs.msg import String, Bool

class StartListener:
    def __init__(self):
        rospy.init_node("start_listener")

        self.pub = rospy.Publisher("/drone/takeoff", Bool, queue_size=10)
        rospy.Subscriber("/serial/recv", String, self.recv_callback)

        self.triggered = False
        self.buffer = ""

        rospy.loginfo("等待串口屏发送 'start' 指令...")
        rospy.spin()

    def recv_callback(self, msg):
        try:
            self.buffer += msg.data
            self.buffer = self.buffer[-10:]  # 保持缓冲长度

            if "start" in self.buffer.lower() and not self.triggered:
                rospy.loginfo("收到 start 指令，发布 /drone/takeoff")
                self.pub.publish(Bool(data=True))	
                self.triggered = True  # 如果希望可重复触发，请注释掉此行
        except Exception as e:
            rospy.logwarn(f"[解析失败] {e}")
            self.buffer = ""

if __name__ == "__main__":
    try:
        StartListener()
    except rospy.ROSInterruptException:
        pass

