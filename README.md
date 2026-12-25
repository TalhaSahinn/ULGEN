# Project Ülgen - Otonom Taret Sistemi

**Project Ülgen**, Robot Programlama dersi kapsamında geliştirilen, ROS 1 (Robot Operating System) ve Gazebo simülasyon ortamı üzerinde çalışan otonom bir taret (savunma sistemi) projesidir. 

Sistem, ortamdaki kamera verisini gerçek zamanlı işleyerek düşman (kırmızı) hedefleri tespit eden görüntü işleme algoritmaları barındırmakta ve tareti bu hedeflere yönlendirmeyi amaçlamaktadır.

## Ekip ve Görev Dağılımı
Bu proje 4 kişilik bir ekip tarafından geliştirilmektedir. Görev dağılımı sistemin farklı modüllerine (Mekanik Tasarım, ROS Haberleşmesi, Motor Kontrolü ve Görüntü İşleme) ayrılmıştır.
* **Görüntü İşleme & Hedef Tespiti:** Muhammed Talha Şahin (OpenCV, Renk Maskeleme, Merkez Koordinat Hesaplama, Mod Kararı: TARAMA / TAKIP / KILITLENDI)
* **Taret Modeli, Dünya & Ölçüm:** Berat (taret modeli, Gazebo dünyası, ölçüm kaydı, tek komutla çalıştırma, koordinasyon)
* **Takip Kontrolü:** Sinem (görsel servo takip, tarama hareketi, motor kontrolü)
* **Hedef Hareketi & Test Senaryoları:** Semiha (Gazebo'da hareketli hedef, test senaryoları)

### Dosya sahipliği
Proje tek bir ROS paketidir (`project_ulgen`). Herkes yalnızca kendi dosyalarını değiştirir:

| Dosya / Klasör | Sorumlu |
|---|---|
| `scripts/dron_tespit.py`, `scripts/mod_karari.py` | Talha |
| `urdf/ulgen_turret.urdf.xacro`, `meshes/`, `model_src/`, `tools/`, `worlds/`, `config/`, `rviz/`, `launch/turret_*.launch`, `scripts/olcum_kaydi.py`, `launch/ulgen.launch`, `msg/` | Berat |
| `scripts/takip_karar.py` | Sinem |
| `scripts/drone_hareketi.py`, `launch/senaryo.launch` | Semiha |

## Kullanılan Teknolojiler
* **İşletim Sistemi:** Ubuntu 20.04 (WSL/VirtualBox)
* **Simülasyon & Altyapı:** ROS 1 Noetic, Gazebo
* **Yazılım Dilleri:** Python 3, XML (URDF/XACRO)
* **Görüntü İşleme:** OpenCV, cv_bridge, Numpy

---

## Proje Dizin Yapısı

Proje içerisindeki paket yapısı standart ROS mimarisine uygun olarak düzenlenmiştir:

* **`launch/`**: Simülasyonu başlatan dosyaları içerir. `gazebo.launch` dosyası, Gazebo ortamını açar, haritayı yükler ve Ülgen'i dünyanın içine yerleştirir.
* **`urdf/`**: Ülgen'in fiziksel tasarım dosyalarını barındırır. Robotun şasesi, taretin döner eklemleri (Pan/Tilt joint'leri) ve üzerindeki sensörlerin geometrik yapıları burada tanımlıdır.
* **`scripts/`**: Sistemin yazılım ve yapay zeka/görüntü işleme kısmıdır. Kameradan gelen ROS görüntü verilerini (`sensor_msgs/Image`) işleyen, HSV renk uzayında kırmızı hedefleri tespit eden ve taretin hareketi için gerekli olan X,Y merkez koordinatlarını hesaplayan Python modüllerini barındırır.

---

## Kurulum ve Derleme

Projeyi kendi bilgisayarınızda çalıştırmak için aşağıdaki adımları sırasıyla terminalinizde uygulayın:

**1. ROS Çalışma Alanına Geçin:**
```bash
cd ~/catkin_ws/src
```
**2. Projeyi Klonlayın:**
```bash
git clone https://github.com/TalhaSahinn/ULGEN.git project_ulgen
```
**3. Gerekli İzinleri Verin**
```bash
chmod +x ~/catkin_ws/src/project_ulgen/scripts/*.py
```
**4. Projeyi Derleyin**
```bash
cd ~/catkin_ws
catkin_make
source devel/setup.bash
```

**Sistemi Çalıştırma**
```bash
roslaunch project_ulgen gazebo.launch
```

---

## Taret Simülasyonu

Gerekli paketler (bir kez):
```bash
sudo apt install ros-noetic-gazebo-ros-pkgs ros-noetic-gazebo-ros-control \
  ros-noetic-ros-controllers ros-noetic-joint-state-publisher-gui ros-noetic-xacro \
  ros-noetic-cv-bridge python3-opencv
```

Çalıştırma:
```bash
# Modeli RViz'de kaydırıcılarla görmek:
roslaunch project_ulgen turret_display.launch

# Gazebo'da taret + kırmızı test hedefi:
roslaunch project_ulgen turret_gazebo.launch          # rviz:=true ile RViz de açılır

# Tareti elle döndürmek (radyan):
rostopic pub -1 /turret/pan_controller/command  std_msgs/Float64 "data: 0.5"
rostopic pub -1 /turret/tilt_controller/command std_msgs/Float64 "data: 0.3"

# Taret kamerasının görüntüsü:
rosrun rqt_image_view rqt_image_view /turret/camera/image_raw
```

### Topic sözleşmesi

| Topic | Tip | Yayınlayan → Dinleyen |
|---|---|---|
| `/turret/camera/image_raw` | sensor_msgs/Image | Gazebo → dron_tespit.py |
| `/turret/target` | project_ulgen/TargetInfo | dron_tespit.py → takip_karar.py |
| `/ulgen/target_coords_list` | geometry_msgs/PoseArray | dron_tespit.py → mod_karari.py, ekip / kontrol |
| `/turret/pan_controller/command` | std_msgs/Float64 | takip_karar.py → Gazebo (+ = sola) |
| `/turret/tilt_controller/command` | std_msgs/Float64 | takip_karar.py → Gazebo (+ = yukarı) |
| `/turret/joint_states` | sensor_msgs/JointState | Gazebo → takip_karar.py |
| `/turret/state` | std_msgs/String | mod_karari.py → herkes (TARAMA/TAKIP/KILITLENDI) |
| `/gazebo/set_model_state` | gazebo_msgs/ModelState | drone_hareketi.py → Gazebo (model adı: `hedef`) |

`TargetInfo` mesajı `msg/TargetInfo.msg` içinde tanımlıdır. Python'da: `from project_ulgen.msg import TargetInfo`
`/ulgen/target_coords_list` formatı: Alanı `> 500` px olan kırmızı hedefler büyükten küçüğe sıralı gelir (`poses[0]` en büyük). `position.x` ve `position.y` normalize merkez hatası (`[-1, 1]`), `position.z` kontur alanıdır; hedef yoksa yayın yapılmaz.
- **`mod_karari.py` notu:** `/ulgen/target_coords_list` okuyup `/turret/state` yayınlar; EMA yumuşatma (`0.4`), histerezis (`tol_x/y=0.20`, `unlock_tol_x/y=0.26`) ve frame sayacı (`5`) aktif.

### Mod Karar Düğümü (`scripts/mod_karari.py`)
Hedef tespiti çıktısına göre taret durumunu (`TARAMA` / `TAKIP` / `KILITLENDI`) yönetir ve `/turret/state` (`std_msgs/String`) topic'ine yayınlar.

- **Girdi topic:** `/ulgen/target_coords_list` (`geometry_msgs/PoseArray`)
- **Çıktı topic:** `/turret/state` (`std_msgs/String`)
- **Kararlılık (Titreme Önleme):**
  - `x` / `y` merkez hatası için üstel yumuşatma (`ema_alpha`) uygulanır.
  - `KILITLENDI` durumuna giriş (`tol_x`, `tol_y`) ve çıkış (`unlock_tol_x`, `unlock_tol_y`) toleransları histerezis ile ayrılmıştır.
  - Kilitlenmenin tekil gürültü frame'leriyle düşmemesi için ardışık frame sayacı (`lock_frames`, `unlock_frames`) kullanılır.

**Çalıştırma:**
```bash
rosrun project_ulgen mod_karari.py
```

### Model notları
- Taret modeli `model_src/ulgen_kamerali.glb` dosyasından üretildi. Model değişirse:
  `python3 tools/split_glb.py model_src/ulgen_kamerali.glb meshes` (gerekli: `pip3 install trimesh`)
- Kamera namlu beşiğinin üstüne sabittir, namluyla birlikte döner (ayrı eklemi yoktur).
- GLB modeli ~17 cm; URDF'te `scale` argümanıyla 10 kat büyütülür (~1.7 m).
- Eklem limitleri: pan ±3.0 rad, tilt −0.17 … +0.70 rad.
- Pozisyon kontrolcüsü verilen açıya anında atlar; yumuşak hareket için kontrolcü adım başına açı değişimini sınırlamalıdır.
- Namlu ucu, kamera görüntüsünde merkezin biraz altında küçük koyu gri bir alan olarak görünür. Bu normaldir.

## Git kuralları
- `main` dalına doğrudan push yapılmaz. Herkes kendi dalında çalışır (`berat/turret-model`, `sinem/control` …) ve Pull Request açar.
- Herkes yalnızca kendi dosyalarını değiştirir. `CMakeLists.txt` ve `package.xml` ortaktır: değiştirmeden önce ekibe haber verin.

## Lisans
MIT
