# dron_tespit.py (Talha) -> turret_controller.py (Sinem)
Header header          # header.stamp = kameranin goruntu zamani
bool detected          # hedef bu karede bulundu mu
float32 error_x        # -1..1  (+) hedef goruntu merkezinin SAGINDA
float32 error_y        # -1..1  (+) hedef goruntu merkezinin USTUNDE
float32 area           # hedefin piksel alani (uzaklik tahmini icin)
