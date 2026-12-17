#!/usr/bin/env python3
import rospy
from std_msgs.msg import Float64
from sensor_msgs.msg import JointState
from project_ulgen.msg import TargetInfo

KP = 0.5
MAX_ADIM = 0.01
PAN_LIMIT = 3.0
TILT_MIN, TILT_MAX = -0.17, 0.70      # YENI

hedef = None
pan = None
tilt = None                            # YENI

def hedef_geldi(msg):
    global hedef
    hedef = msg

def eklem_geldi(msg):
    global pan, tilt
    if pan is None:
        pan = msg.position[msg.name.index("pan_joint")]
        tilt = msg.position[msg.name.index("tilt_joint")]   # YENI

def sinirla(deger, alt, ust):
    return max(alt, min(ust, deger))

rospy.init_node("takip_karar")
rospy.Subscriber("/turret/target", TargetInfo, hedef_geldi, queue_size=1)
rospy.Subscriber("/turret/joint_states", JointState, eklem_geldi, queue_size=1)
pan_pub = rospy.Publisher("/turret/pan_controller/command", Float64, queue_size=1)
tilt_pub = rospy.Publisher("/turret/tilt_controller/command", Float64, queue_size=1)  # YENI

dongu = rospy.Rate(30)
while not rospy.is_shutdown():
    if pan is not None and hedef is not None and hedef.detected:
        # pan: sagdaysa (+) aci azalir
        adim = sinirla(-KP * hedef.error_x, -MAX_ADIM, MAX_ADIM)
        pan = sinirla(pan + adim, -PAN_LIMIT, PAN_LIMIT)
        # tilt: yukaridaysa (+) aci artar                    # YENI
        adim = sinirla(KP * hedef.error_y, -MAX_ADIM, MAX_ADIM)
        tilt = sinirla(tilt + adim, TILT_MIN, TILT_MAX)
        pan_pub.publish(pan)
        tilt_pub.publish(tilt)                               # YENI
    dongu.sleep()