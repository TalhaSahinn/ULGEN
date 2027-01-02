#!/usr/bin/env python3
import math
import rospy
from gazebo_msgs.msg import ModelState


def hedef_konumu(senaryo, t, hiz):
    """Senaryoya ve zamana gore hedefin (x, y, z) konumunu dondurur."""
    if senaryo == 1:
        # Sabit hedef: biraz solda ve yukarida durur (+y = sol)
        return (8.0, 1.0, 1.5)

    if senaryo == 2:
        # Dairesel ucus: merkez (8, 0, 2), yaricap 2 m
        R = 2.0
        w = hiz / R                      # donus hizi (rad/s)
        y = R * math.cos(w * t)
        z = 2.0 + R * math.sin(w * t)
        return (8.0, y, z)

    if senaryo == 3:
        # Sekiz rotasi: yatayda 3 m, dikeyde 1 m ve iki kat hizli salinim
        w = hiz / 3.0
        y = 3.0 * math.sin(w * t)
        z = 2.0 + 1.0 * math.sin(2.0 * w * t)
        return (8.0, y, z)

    return (8.0, 0.0, 1.5)   # diger senaryolari sonra yazacagiz


def mesaj_yap(model_adi, x, y, z):
    """Gazebo'ya 'bu modeli su konuma koy' diyen mesaji hazirlar."""
    m = ModelState()
    m.model_name = model_adi
    m.reference_frame = "world"
    m.pose.position.x = x
    m.pose.position.y = y
    m.pose.position.z = z
    m.pose.orientation.w = 1.0   # donmemis (duz) durus
    return m


def saat_bekle():
    """Simulasyon saati Gazebo'dan gelene kadar (0 iken) bekler."""
    while rospy.Time.now().to_sec() == 0.0 and not rospy.is_shutdown():
        rospy.sleep(0.1)
    return rospy.Time.now()


rospy.init_node("drone_hareketi")
senaryo = int(rospy.get_param("~senaryo", 1))
hiz = float(rospy.get_param("~hiz", 1.0))
pub = rospy.Publisher("/gazebo/set_model_state", ModelState, queue_size=1)
rospy.loginfo("Senaryo %d, hiz %.2f m/s", senaryo, hiz)

baslangic = saat_bekle()
dongu = rospy.Rate(30)   # saniyede 30 kez konum gonder

while not rospy.is_shutdown():
    t = (rospy.Time.now() - baslangic).to_sec()
    if t < 0:                       # Gazebo Reset: saat geri gitti
        baslangic = rospy.Time.now()
        t = 0.0
    x, y, z = hedef_konumu(senaryo, t, hiz)
    pub.publish(mesaj_yap("hedef", x, y, z))
    try:
        dongu.sleep()
    except rospy.ROSTimeMovedBackwardsException:
        pass                        # Reset sirasinda uyku bozulur; devam et
    except rospy.ROSInterruptException:
        break                       # Ctrl+C: sessizce kapan