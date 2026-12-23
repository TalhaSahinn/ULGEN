#!/usr/bin/env python3
import rospy
from sensor_msgs.msg import Image
from geometry_msgs.msg import PoseArray , Pose
from cv_bridge import CvBridge
from project_ulgen.msg import TargetInfo
import cv2
import numpy as np



class Dron_tespit:
  def __init__(self):
    self.bridge=CvBridge()

    self.targets_pub = rospy.Publisher(
      "/ulgen/target_coords_list",
      PoseArray,
      queue_size = 1,
    )

    self.target_info_pub = rospy.Publisher(
      "/turret/target",
      TargetInfo,
      queue_size = 1

    )


    self.image_sub = rospy.Subscriber(
      "/turret/camera/image_raw",
      Image,
      self.image_callback,
      queue_size = 1,
      buff_size = 2**24
    )


  def image_callback(self,msg):
    frame =self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
    height,width = frame.shape[:2]


    hsv = cv2.cvtColor(frame,cv2.COLOR_BGR2HSV)

    alt_kirmizi1 = np.array([0,120,70])
    ust_kirmizi1 = np.array([10,255,255])
    mask1 = cv2.inRange(hsv, alt_kirmizi1,ust_kirmizi1)

    alt_kirmizi2 = np.array([170,120,70])
    ust_kirmizi2 = np.array([180,255,255])
    mask2 = cv2.inRange(hsv, alt_kirmizi2, ust_kirmizi2)


    dron_mask = cv2.bitwise_or(mask1,mask2)
    dron_mask = cv2.erode(dron_mask, None,  iterations = 2)
    dron_mask = cv2.dilate(dron_mask, None, iterations = 2)

    contours, _ = cv2.findContours(dron_mask,cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

    hedefler = []
    for cnt in contours:
      area = cv2.contourArea(cnt)
      if area <= 100:
        continue

      M = cv2.moments(cnt)
      if M["m00"]  == 0:
        continue

      center_x = int(M["m10"] / M["m00"])
      center_y = int(M["m10"] if False  else M["m01"] / M["m00"])


      err_x = (center_x - width  / 2.0) / (width / 2.0)
      err_y = (center_y - height / 2.0) / (height / 2.0)


      hedefler.append({
        "area" : float(area),
        "err_x": float(err_x),
        "err_y" : float(err_y),
        "cx" : center_x,
        "cy" : center_y,
        "bbox" : cv2.boundingRect(cnt),
      })


    hedefler.sort(key=lambda item: item["area"], reverse = True)

    durum_metni = "KIRMIZI GORUNMEDI"
    renk = (0,0,255)

    if hedefler:
      pose_array = PoseArray()
      pose_array.header.stamp = msg.header.stamp
      pose_array.header.frame_id = msg.header.frame_id or "camera_optical_frame"


      for h in hedefler:
        p = Pose()
        p.position.x = h["err_x"]
        p.position.y = h["err_y"]
        p.position.z = h["area"]
        pose_array.poses.append(p)

      self.targets_pub.publish(pose_array)


      en_buyuk = hedefler[0]
      cx, cy = en_buyuk["cx"] , en_buyuk["cy"]
      x, y, w, h_box  = en_buyuk["bbox"]

      durum_metni = f"Kirmizi ({len(hedefler)} adet) - MAX ({cx}, {cy})"
      renk = (0,255,0)


      cv2.circle(frame, (cx,cy), 6, (255,0,0) ,-1)
      cv2.rectangle(frame, (x,y), (x+w, y+ h_box), (0,255,0),2)

      target_msg = TargetInfo()
      target_msg.detected = True
      target_msg.error_x = float(en_buyuk["err_x"])
      target_msg.error_y = float(-en_buyuk["err_y"])
      target_msg.area = float(en_buyuk["area"])
      target_msg.header.stamp = msg.header.stamp
    else:
      target_msg = TargetInfo()
      target_msg.detected = False
      target_msg.error_x = 0.0
      target_msg.error_y = 0.0
      target_msg.header.stamp = msg.header.stamp
    self.target_info_pub.publish(target_msg)

    cv2.putText(
      frame,
      durum_metni,
      (15,35),
      cv2.FONT_HERSHEY_SIMPLEX,
      0.8,
      renk,
      2,
    )

    cv2.imshow("Kamera Akisi", frame)
    cv2.waitKey(1)


if __name__ == '__main__':
  rospy.init_node("dron_tespit_node", anonymous = True)

  detector = Dron_tespit()

  try:
    rospy.spin()
  except KeyboardInterrupt:
    cv2.destroyAllWindows()


