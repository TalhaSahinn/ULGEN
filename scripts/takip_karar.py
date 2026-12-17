#!/usr/bin/env python3
import rospy
from std_msgs.msg import Float64
from sensor_msgs.msg import JointState
from project_ulgen.msg import TargetInfo

KP = 0.5          # kazanç: hataya göre ne kadar dönelim
MAX_ADIM = 0.01   # bir döngüde en fazla dönüş (radyan)
PAN_LIMIT = 3.0   # eklem limiti

hedef = None      # son gelen hedef mesajı
pan = None        # tarete gönderdiğimiz pan açısı

def hedef_geldi(msg):
    global hedef
    hedef = msg

def eklem_geldi(msg):
    global pan
    if pan is None:   # sadece ilk açılışta tareti nerede bulduysak oradan başla
        pan = msg.position[msg.name.index("pan_joint")]

def sinirla(deger, alt, ust):
    return max(alt, min(ust, deger))

rospy.init_node("takip_karar")
rospy.Subscriber("/turret/target", TargetInfo, hedef_geldi, queue_size=1)
rospy.Subscriber("/turret/joint_states", JointState, eklem_geldi, queue_size=1)
pan_pub = rospy.Publisher("/turret/pan_controller/command", Float64, queue_size=1)

dongu = rospy.Rate(30)    # saniyede 30 kez
while not rospy.is_shutdown():
    if pan is not None and hedef is not None and hedef.detected:
        adim = -KP * hedef.error_x                  # sağdaysa (+) açı azalır
        adim = sinirla(adim, -MAX_ADIM, MAX_ADIM)   # zıplamasın
        pan = sinirla(pan + adim, -PAN_LIMIT, PAN_LIMIT)
        pan_pub.publish(pan)
    dongu.sleep()