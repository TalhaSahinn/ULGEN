#!/usr/bin/env python3

import rospy #ros kütüphanesini dahil ettik 
import csv
from std_msgs.msg import String #topic üzerinden mesaj tipini öğrendikten sonra 
#from Paket_adı.msg import Tip_adı
from project_ulgen.msg import TargetInfo
from sensor_msgs.msg import JointState
from gazebo_msgs.msg import ModelStates

mod="yok"
tespit = False
hata_x=0.0
hata_y=0.0
alan=0.0
pan=0.0
tilt=0.0
hedef_x=0.0
hedef_y=0.0
hedef_z=0.0
hedef2_x=0.0
hedef2_y=0.0
hedef2_z=0.0

def mod_geldi(msg):	
    global mod 
    if msg.data != mod:
        rospy.loginfo("durum degisti: %s => %s",mod,msg.data)
    mod = msg.data
   
def hedef_geldi(msg):
    global tespit,hata_x,hata_y,alan
    
    hata_x=msg.error_x
    hata_y=msg.error_y#buradaki adlara ulaşmak için rostpicden node'u dinle daha sonra rosmsg show ile adları al 
    tespit=msg.detected
    alan=msg.area
    
def aci_geldi(msg):
    global pan,tilt
    pan=msg.position[0]
    tilt=msg.position[1]

def konum_geldi(msg):
    global hedef_x,hedef_y,hedef_z,hedef2_x,hedef2_y,hedef2_z
    i = msg.name.index("hedef")#hedef sürekli değişebilir yani drone bu yüzden kaçıncı sırada olduğu bilgisini alıyoruz .
    hedef_x=msg.pose[i].position.x
    hedef_y=msg.pose[i].position.y
    hedef_z=msg.pose[i].position.z
    i = msg.name.index("hedef_2")
    hedef2_x=msg.pose[i].position.x
    hedef2_y=msg.pose[i].position.y
    hedef2_z=msg.pose[i].position.z
def kaydet(event): 
    zaman = rospy.Time.now().to_sec()
    yazici.writerow([zaman,mod,tespit,hata_x,hata_y,alan,pan,tilt,hedef_x,hedef_y,hedef_z,hedef2_x,hedef2_y,hedef2_z])

rospy.init_node("olcum_kaydi")
dosya_adi=rospy.get_param("~dosya","olcum.csv")
dosya=open(dosya_adi,"w")
yazici=csv.writer(dosya)
yazici.writerow(["zaman", "mod", "tespit", "hata_x", "hata_y", "alan", "pan", "tilt", "hedef_x", "hedef_y", "hedef_z", "hedef2_x", "hedef2_y", "hedef2_z"])
rospy.Subscriber("/gazebo/model_states",ModelStates,konum_geldi,queue_size=1)
rospy.Subscriber("/turret/joint_states",JointState,aci_geldi,queue_size=1)
rospy.Subscriber("/turret/target",TargetInfo,hedef_geldi,queue_size=1)#/turret/target'a mesaj gelince hedef_geldi'yi çalıştır.
rospy.Subscriber("/turret/state",String,mod_geldi,queue_size=1)#/turret/state'e mesaj gelince mod_geldi yi çalıştır
rospy.Timer(rospy.Duration(0.05), kaydet)
rospy.on_shutdown(dosya.close)
rospy.loginfo("olcum kaydi dugumu basladi")
rospy.spin()
