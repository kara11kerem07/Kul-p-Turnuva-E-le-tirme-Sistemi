 """Kulüp Turnuva Eşleştirme Sistemi – giriş noktası.

Çalıştırma:  python main.py
Proje sahibi: Kerem Kara · 202413211042 · Görsel Programlama 2026–2027 Güz
"""
import logging
import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication, QMessageBox

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))  # paketler doğrudan import edilebilsin

from database.database_manager import VeritabaniHatasi, VeritabaniYoneticisi  # noqa: E402
from ui.main_window import AnaPencere  # noqa: E402

LOG_DOSYASI = KOK / "logs" / "uygulama.log"
DB_DOSYASI = KOK / "data" / "turnuva.db"
EXPORT_KLASORU = KOK / "exports"


def log_ayarla():
    (KOK / "logs").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.FileHandler(LOG_DOSYASI, encoding="utf-8"), logging.StreamHandler(sys.stdout)])


def main():
    log_ayarla()
    log = logging.getLogger("main")
    EXPORT_KLASORU.mkdir(exist_ok=True)
    (KOK / "data").mkdir(exist_ok=True)

    app = QApplication(sys.argv)
    app.setApplicationName("Kulüp Turnuva Eşleştirme Sistemi")

    try:
        db = VeritabaniYoneticisi(DB_DOSYASI)
    except VeritabaniHatasi as e:
        QMessageBox.critical(None, "Veritabanı Hatası", str(e))
        return 1

    def kapanista():
        try:
            db.conn.commit()
            db.kapat()
        except Exception:
            log.exception("Kapatma sırasında hata")

    app.aboutToQuit.connect(kapanista)

    try:
        pencere = AnaPencere(db, EXPORT_KLASORU)
        pencere.show()
    except Exception as e:
        log.exception("Arayüz başlatılamadı")
        QMessageBox.critical(None, "Başlatma Hatası", f"Arayüz açılamadı:\n{e}")
        return 1

    log.info("Uygulama açıldı. Veritabanı: %s", DB_DOSYASI)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
