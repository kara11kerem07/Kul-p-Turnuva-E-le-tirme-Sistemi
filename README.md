# Kulüp Turnuva Eşleştirme Sistemi

**Kütahya Dumlupınar Üniversitesi · Mühendislik Fakültesi · Yazılım Mühendisliği Bölümü**
Görsel Programlama – Dönem Projesi · 2026–2027 Güz

| | |
|---|---|
| **Proje** | Kulüp Turnuva Eşleştirme Sistemi |
| **Öğrenci** | Kerem Kara |
| **Öğrenci No** | 202413211042 |
| **Öğretim Elemanı** | Dr. Naciye Nur Arslan |
| **Arayüz** | PyQt6 (Python 3.x) |
| **Veritabanı** | SQLite |
| **Grafikler** | Matplotlib |
| **Veri aktarımı** | Pandas / CSV, ReportLab / PDF |

## Ne yapar?

Satranç, masa tenisi, e-spor veya tüy topu gibi kulüp içi turnuvalarda oyuncu kayıtlarını tutar, turlar bazında
otomatik rakip eşleştirmesi yapar, maç skorlarını işler ve anlık puan/sıralama tablosu ile istatistiksel
grafikleri üretir. Bütün veriler SQLite veritabanında saklanır; program kapatılıp açıldığında kayıtlar korunur.

## Kurulum

```bash
pip install -r requirements.txt
python main.py
```

Python 3.10 veya üzeri önerilir (projede `X | None` tip gösterimi kullanılıyor).

## Hızlı deneme (demo)

Hiç veri girmeden uygulamayı görmek için: **Ayarlar → 🧪 Demo Verisi Yükle**.
8 örnek oyuncu (kulüp no `DEMO-01`…`DEMO-08`) ve ilk iki turu oynanmış bir İsviçre turnuvası eklenir.
Böylece sıralama tablosu ve grafikler dolu gelir; **Tur ve Eşleştirme** sayfasından 3. turu oluşturup
sistemi baştan sona deneyebilirsiniz. Demo kayıtları `DEMO-` ön ekiyle eklendiği için kendi kayıtlarınızla
karışmaz ve demo yüklemek mevcut hiçbir kaydı silmez/değiştirmez.

## Ekranlar

| # | Ekran | İşlev |
|---|---|---|
| 1 | Ana Sayfa (Dashboard) | 6 istatistik kartı, son oyuncular, son maçlar, ilk 5 sıralama, son işlemler, turnuva durumu |
| 2 | Oyuncu Yönetimi | Ekleme, güncelleme, silme/erteleme, anlık arama, durum ve ELO filtresi |
| 3 | Turnuva Yönetimi | Turnuva oluşturma, oyuncu seçimi, başlatma, tamamlama, arşivleme |
| 4 | Tur ve Eşleştirme | Otomatik eşleştirme, masa kartları, detay/skor butonları |
| 5 | Skor Girişi | Maç seçimi, skor doğrulama, kaydet/düzelt, puanların anında işlenmesi |
| 6 | Sıralama Tablosu | Puan›Averaj›Galibiyet›ELO sıralaması, ilk üçe madalya, CSV dışa aktarma |
| 7 | İstatistikler ve Grafikler | 6 Matplotlib grafiği, turnuva seçimi |
| 8 | Raporlama | 5 ayrı CSV çıktısı + PDF turnuva raporu |
| 9 | Ayarlar | Yönetici adı, demo verisi, veritabanı bilgisi, yedek alma |

## OOP yapısı

```
main.py                        Giriş noktası, log ve veritabanı kurulumu
database/database_manager.py   VeritabaniYoneticisi  – bağlantı, şema, CRUD, transaction
models/oyuncu.py               Oyuncu                – doğrulama, istatistik alanları
models/mac.py                  Mac                   – skor doğrulama, puan kuralları
models/turnuva.py              Turnuva               – tür/durum doğrulaması
managers/eslesme_yonetici.py   EslesmeYonetici       – İsviçre (geri izleme) ve lig (çember) algoritmaları
managers/siralama_yonetici.py  SiralamaYoneticisi    – puan/averaj hesabı, sıralama
managers/turnuva_yonetici.py   TurnuvaYoneticisi     – turnuva yaşam döngüsü, tur, skor işleme
managers/rapor_yonetici.py     RaporYoneticisi       – CSV (Pandas) ve PDF (ReportLab)
ui/main_window.py              AnaPencere             – sidebar + sayfa yığını
ui/*_page.py                   Sayfalar               – 4 temel ekran + dashboard, grafik, rapor, ayar
```

Grafik çizimi (`ui.istatistik_page.grafik_ciz`) arayüzden bağımsız bir fonksiyondur; bu yüzden testlerde de
kullanılabilir.

## İş kuralları

**Puanlama:** Galibiyet 1 · Beraberlik 0,5 · Mağlubiyet 0 · BYE 1. BYE alan oyuncuya puan otomatik verilir,
maç sayısına ve averaja işlemez.

**Sıralama önceliği:** Toplam puan → Averaj → Galibiyet → ELO → ad.

**İsviçre eşleştirmesi:** Oyuncular puana göre sıralanır; sıradaki ilk oyuncu, daha önce karşılaşmadığı en
yakın puanlı rakiple eşleştirilir. Kısıt çözülemezse geri izleme ile diğer dallar denenir; hiçbiri çözüm
vermezse sistem bunu gizlemez, en az tekrar içeren eşleştirmeyi kurar ve kullanıcıya uyarı gösterir.
Tek sayıda oyuncu varsa BYE, daha önce BYE almamış en alttaki oyuncuya verilir.

**Veri bütünlüğü:**
- Kulüp numarası tektir; tekrarı reddedilir.
- Bir oyuncu aynı turda iki maça atanamaz (veritabanı tetikleyicisi).
- Aynı tur için ikinci kez eşleştirme yapılamaz.
- Skorlar negatif olamaz, boş bırakılamaz.
- Bir maç yalnızca bir kez puanlanır. Skor düzeltildiğinde sıralama maçlardan **sıfırdan** yeniden
  hesaplandığı için eski sonucun puan etkisi geri alınır, çift puan oluşmaz.
- Turnuva/maç geçmişi olan oyuncu silinemez; bunun yerine pasife alınır.
- Tamamlanan turnuvaya yeni tur eklenemez, skoru değiştirilemez.

## Veritabanı şeması

`Player`, `Tournament`, `TournamentPlayer`, `Round`, `Match`, `Standings` (raporda planlanan tablolar) ve ek
olarak `Islem` (son işlemler kaydı) ile `Ayar` (aktif turnuva, yönetici adı) tabloları. Yabancı anahtarlar
`ON DELETE CASCADE/RESTRICT` ile tanımlı, `PRAGMA foreign_keys=ON` açıktır. Şema `database_manager.SEMA`
içinde tek yerde durur.

Veritabanı dosyası: `data/turnuva.db` · Log dosyası: `logs/uygulama.log` · Dışa aktarımlar: `exports/`

## Testler

Arayüz açmadan iş mantığını sınar (pytest gerekmez):

```bash
python -m tests.calistir
```

Kapsam: tablo şeması ve yabancı anahtar, oyuncu CRUD + doğrulama + Türkçe arama + silme koruması, puan/skor
kuralları, İsviçre ve lig algoritmaları (tekrar yasağı, BYE dağıtımı, çözümsüz durum uyarısı), turnuva
yaşam döngüsü, skor düzeltmede çift puanlama olmaması, kalıcılık (dosyayı kapat-aç), CSV ve PDF çıktıları,
demo verisi.
