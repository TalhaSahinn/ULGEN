#!/usr/bin/env python3
import rospy
from geometry_msgs.msg import PoseArray
from std_msgs.msg import String


class ModKarari:
  def __init__(self):
    self.tol_x = float(rospy.get_param("~tol_x",0.20))
    self.tol_y = float(rospy.get_param("~tol_y",0.20))
    self.unlock_tol_x = float(rospy.get_param("~unlock_tol_x",0.26))
    self.unlock_tol_y = float(rospy.get_param("~unlock_tol_y",0.26))
    self.unlock_frames_req = int(rospy.get_param("~unlock_frames", 5))
    self.ema_alpha = float(rospy.get_param("~ema_alpha", 0.4))
    self.min_area = float(rospy.get_param("~min_area",100.0))
    self.lock_frames_req = int(rospy.get_param("~lock_frames", 5))
    self.lost_timeout = float(rospy.get_param("~lost_timeout", 0.5))
    publish_rate = float(rospy.get_param("~publish_rate", 20.0))

    self.unlock_count = 0
    self.filt_x = None
    self.filt_y = None
    self.last_seen = rospy.Time(0)
    self.lock_count = 0
    self.state = "TARAMA"

    self.state_pub = rospy.Publisher("/turret/state",String, queue_size = 1)
    rospy.Subscriber(
      "/ulgen/target_coords_list",
      PoseArray,
      self.targets_cb,
      queue_size = 1

    )

    rospy.Timer(rospy.Duration(1.0 / max(publish_rate,1.0)),self.timer_cb)


  def targets_cb(self, msg:PoseArray):
    valid = [p for p in msg.poses if p.position.z >= self.min_area]

    if not valid:
      return


    self.last_seen = rospy.Time.now()
    target = valid[0]

    if self.filt_x is None:
      self.filt_x, self.filt_y = target.position.x, target.position.y
    else:
      self.filt_x = self.ema_alpha * target.position.x + (1.0 - self.ema_alpha) * self.filt_x
      self.filt_y = self.ema_alpha * target.position.y + (1.0 - self.ema_alpha) * self.filt_y


    in_lock = abs(self.filt_x) <= self.tol_x and abs(self.filt_y) <= self.tol_y
    in_hold = abs(self.filt_x) <= self.unlock_tol_x and abs(self.filt_y) <= self.unlock_tol_y

    if self.state == "KILITLENDI":
      if in_hold:
        self.unlock_count = 0
      else:
        self.unlock_count += 1
        if self.unlock_count >= self.unlock_frames_req:
          self.state = "TAKIP"
          self.lock_count = 0
          self.unlock_count = 0
          self.filt_x = None
          self.filt_y = None

    else:
      if in_lock:
        self.lock_count += 1
        self.unlock_count = 0
        if self.lock_count >= self.lock_frames_req:
          self.state = "KILITLENDI"

      else:
        self.lock_count = 0
        self.state = "TAKIP"



  def timer_cb(self, _event):
    now = rospy.Time.now()
    if self.last_seen == rospy.Time(0):
      self.state = "TARAMA"
      self.lock_count = 0
    elif (now - self.last_seen).to_sec() > self.lost_timeout:
      self.state = "TARAMA"
      self.lock_count = 0

    self.state_pub.publish(String(data=self.state))



if __name__ == "__main__":
  rospy.init_node("mod_karari_node")
  ModKarari()
  rospy.spin()







