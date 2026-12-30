"""SQLite veritabanı yönetimi: bağlantı, tablo oluşturma, CRUD ve transaction."""
import logging
import sqlite3
from contextlib import contextmanager
from datetime import datetime

log = logging.getLogger(__name__)


class VeritabaniHatasi(Exception):
    """Kullanıcıya gösterilebilecek Türkçe veritabanı hatası."""


SEMA = """
CREATE TABLE IF NOT EXISTS Player (
    player_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_soyad       TEXT NOT NULL CHECK(length(trim(ad_soyad)) > 0),
    kulup_no       TEXT NOT NULL UNIQUE,
    elo_puan       INTEGER NOT NULL CHECK(elo_puan BETWEEN 0 AND 3500),
    katilim_durumu TEXT NOT NULL DEFAULT 'Aktif' CHECK(katilim_durumu IN ('Aktif','Pasif')),
    kayit_tarihi   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS Tournament (
    tournament_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    turnuva_adi      TEXT NOT NULL,
    aciklama         TEXT DEFAULT '',
    turnuva_turu     TEXT NOT NULL CHECK(turnuva_turu IN ('İsviçre Sistemi','Lig Usulü')),
    baslangic_tarihi TEXT NOT NULL,
    toplam_tur       INTEGER NOT NULL CHECK(toplam_tur > 0),
    durum            TEXT NOT NULL DEFAULT 'Hazırlanıyor'
                     CHECK(durum IN ('Hazırlanıyor','Devam Ediyor','Tamamlandı')),
    arsiv            INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS TournamentPlayer (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    tournament_id    INTEGER NOT NULL REFERENCES Tournament(tournament_id) ON DELETE CASCADE,
    player_id        INTEGER NOT NULL REFERENCES Player(player_id) ON DELETE RESTRICT,
    baslangic_puani  INTEGER NOT NULL DEFAULT 0,
    UNIQUE(tournament_id, player_id)
);
CREATE TABLE IF NOT EXISTS Round (
    round_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    tournament_id    INTEGER NOT NULL REFERENCES Tournament(tournament_id) ON DELETE CASCADE,
    tur_no           INTEGER NOT NULL,
    baslangic_tarihi TEXT NOT NULL,
    durum            TEXT NOT NULL DEFAULT 'Devam Ediyor',
    UNIQUE(tournament_id, tur_no)
);
CREATE TABLE IF NOT EXISTS Match (
    match_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    round_id      INTEGER NOT NULL REFERENCES Round(round_id) ON DELETE CASCADE,
    tournament_id INTEGER NOT NULL REFERENCES Tournament(tournament_id) ON DELETE CASCADE,
    oyuncu1_id    INTEGER NOT NULL REFERENCES Player(player_id) ON DELETE RESTRICT,
    oyuncu2_id    INTEGER REFERENCES Player(player_id) ON DELETE RESTRICT,
    skor1         INTEGER CHECK(skor1 IS NULL OR skor1 >= 0),
    skor2         INTEGER CHECK(skor2 IS NULL OR skor2 >= 0),
    kazanan_id    INTEGER REFERENCES Player(player_id),
    masa_no       INTEGER NOT NULL,
    durum         TEXT NOT NULL DEFAULT 'Bekliyor' CHECK(durum IN ('Bekliyor','Tamamlandı')),
    bye_durumu    INTEGER NOT NULL DEFAULT 0,
    CHECK(oyuncu2_id IS NULL OR oyuncu1_id <> oyuncu2_id),
    UNIQUE(round_id, masa_no)
);
CREATE TABLE IF NOT EXISTS Standings (
    standings_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    tournament_id INTEGER NOT NULL REFERENCES Tournament(tournament_id) ON DELETE CASCADE,
    player_id     INTEGER NOT NULL REFERENCES Player(player_id) ON DELETE RESTRICT,
    toplam_puan   REAL NOT NULL DEFAULT 0,
    galibiyet     INTEGER NOT NULL DEFAULT 0,
    beraberlik    INTEGER NOT NULL DEFAULT 0,
    maglubiyet    INTEGER NOT NULL DEFAULT 0,
    averaj        INTEGER NOT NULL DEFAULT 0,
    oynanan_mac   INTEGER NOT NULL DEFAULT 0,
    UNIQUE(tournament_id, player_id)
);
CREATE TABLE IF NOT EXISTS Islem (
    islem_id INTEGER PRIMARY KEY AUTOINCREMENT,
    zaman    TEXT NOT NULL,
    mesaj    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS Ayar (
    anahtar TEXT PRIMARY KEY,
    deger   TEXT
);
CREATE INDEX IF NOT EXISTS idx_player_ad ON Player(ad_soyad);
CREATE INDEX IF NOT EXISTS idx_tp_turnuva ON TournamentPlayer(tournament_id);
CREATE INDEX IF NOT EXISTS idx_round_turnuva ON Round(tournament_id);
CREATE INDEX IF NOT EXISTS idx_match_round ON Match(round_id);
CREATE INDEX IF NOT EXISTS idx_match_turnuva ON Match(tournament_id);
CREATE INDEX IF NOT EXISTS idx_match_o1 ON Match(oyuncu1_id);
CREATE INDEX IF NOT EXISTS idx_match_o2 ON Match(oyuncu2_id);
CREATE INDEX IF NOT EXISTS idx_standings_turnuva ON Standings(tournament_id);

-- Aynı oyuncunun aynı turda iki kez eşleşmesini engeller
CREATE TRIGGER IF NOT EXISTS trg_ayni_tur_tek_mac
BEFORE INSERT ON Match
BEGIN
    SELECT RAISE(ABORT, 'Bir oyuncu aynı turda birden fazla maça atanamaz.')
    WHERE EXISTS (
        SELECT 1 FROM Match m WHERE m.round_id = NEW.round_id AND (
            m.oyuncu1_id IN (NEW.oyuncu1_id, NEW.oyuncu2_id) OR
            (m.oyuncu2_id IS NOT NULL AND m.oyuncu2_id IN (NEW.oyuncu1_id, NEW.oyuncu2_id))
        )
    );
END;
"""


class VeritabaniYoneticisi:
    """SQLite bağlantısı, tablo oluşturma, CRUD işlemleri ve transaction yönetimi."""

    def __init__(self, db_yolu):
        self.db_yolu = str(db_yolu)
        self._derinlik = 0
        try:
            self.conn = sqlite3.connect(self.db_yolu)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.tablolari_olustur()
        except sqlite3.Error as e:
            log.exception("Veritabanı bağlantı hatası")
            raise VeritabaniHatasi(f"Veritabanına bağlanılamadı: {e}") from e

    # ------------------------------------------------------------ temel
    def tablolari_olustur(self):
        self.conn.executescript(SEMA)
        self.conn.commit()

    def kapat(self):
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    @contextmanager
    def transaction(self):
        """İç içe kullanılabilen transaction. Hata olursa tüm işlem geri alınır."""
        self._derinlik += 1
        try:
            yield self.conn
            self._derinlik -= 1
            if self._derinlik == 0:
                self.conn.commit()
        except Exception:
            self._derinlik -= 1
            if self._derinlik == 0:
                self.conn.rollback()
            raise

    def sorgu(self, sql, params=()):
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    def tek(self, sql, params=()):
        r = self.conn.execute(sql, params).fetchone()
        return dict(r) if r else None

    def deger(self, sql, params=()):
        r = self.conn.execute(sql, params).fetchone()
        return r[0] if r else None

    def calistir(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        if self._derinlik == 0:
            self.conn.commit()
        return cur.lastrowid

    # ------------------------------------------------------------ ayar / işlem
    def ayar_getir(self, anahtar, varsayilan=None):
        v = self.deger("SELECT deger FROM Ayar WHERE anahtar=?", (anahtar,))
        return varsayilan if v is None else v

    def ayar_kaydet(self, anahtar, deger):
        self.calistir("INSERT INTO Ayar(anahtar,deger) VALUES(?,?) "
                      "ON CONFLICT(anahtar) DO UPDATE SET deger=excluded.deger", (anahtar, str(deger)))

    def islem_ekle(self, mesaj):
        self.calistir("INSERT INTO Islem(zaman,mesaj) VALUES(?,?)",
                      (datetime.now().strftime("%d.%m.%Y %H:%M"), mesaj))

    def son_islemler(self, limit=8):
        return self.sorgu("SELECT zaman, mesaj FROM Islem ORDER BY islem_id DESC LIMIT ?", (limit,))

    # ------------------------------------------------------------ oyuncu CRUD
    def oyuncu_ekle(self, oyuncu):
        oyuncu.dogrula()
        try:
            pid = self.calistir(
                "INSERT INTO Player(ad_soyad,kulup_no,elo_puan,katilim_durumu,kayit_tarihi) VALUES(?,?,?,?,?)",
                (oyuncu.ad_soyad.strip(), oyuncu.kulup_no.strip(), int(oyuncu.elo_puan),
                 oyuncu.katilim_durumu, oyuncu.kayit_tarihi or datetime.now().strftime("%Y-%m-%d")))
        except sqlite3.IntegrityError as e:
            if "kulup_no" in str(e):
                raise VeritabaniHatasi(f"'{oyuncu.kulup_no}' kulüp numarası başka bir oyuncuya ait.") from e
            raise VeritabaniHatasi(f"Oyuncu kaydedilemedi: {e}") from e
        oyuncu.player_id = pid
        self.islem_ekle(f"Oyuncu eklendi: {oyuncu.ad_soyad}")
        return pid

    def oyuncu_guncelle(self, oyuncu):
        if not oyuncu.player_id:
            raise VeritabaniHatasi("Güncellenecek oyuncu seçilmedi.")
        oyuncu.dogrula()
        try:
            self.calistir("UPDATE Player SET ad_soyad=?, kulup_no=?, elo_puan=?, katilim_durumu=? WHERE player_id=?",
                          (oyuncu.ad_soyad.strip(), oyuncu.kulup_no.strip(), int(oyuncu.elo_puan),
                           oyuncu.katilim_durumu, oyuncu.player_id))
        except sqlite3.IntegrityError as e:
            raise VeritabaniHatasi(f"'{oyuncu.kulup_no}' kulüp numarası başka bir oyuncuya ait.") from e
        self.islem_ekle(f"Oyuncu güncellendi: {oyuncu.ad_soyad}")

    def oyuncu_gecmisi_var(self, player_id):
        return bool(self.deger(
            "SELECT EXISTS(SELECT 1 FROM Match WHERE oyuncu1_id=? OR oyuncu2_id=?) OR "
            "EXISTS(SELECT 1 FROM TournamentPlayer WHERE player_id=?)", (player_id, player_id, player_id)))

    def oyuncu_sil(self, player_id):
        """Maç/turnuva geçmişi olan oyuncu silinmez; VeritabaniHatasi fırlatılır."""
        if self.oyuncu_gecmisi_var(player_id):
            raise VeritabaniHatasi("Bu oyuncunun turnuva/maç geçmişi var. Veri bütünlüğü için silinemez; "
                                   "bunun yerine pasife alabilirsiniz.")
        ad = self.deger("SELECT ad_soyad FROM Player WHERE player_id=?", (player_id,))
        if ad is None:
            raise VeritabaniHatasi("Oyuncu bulunamadı.")
        with self.transaction():
            self.calistir("DELETE FROM Standings WHERE player_id=?", (player_id,))
            self.calistir("DELETE FROM Player WHERE player_id=?", (player_id,))
        self.islem_ekle(f"Oyuncu silindi: {ad}")

    def oyuncu_pasife_al(self, player_id):
        self.calistir("UPDATE Player SET katilim_durumu='Pasif' WHERE player_id=?", (player_id,))
        ad = self.deger("SELECT ad_soyad FROM Player WHERE player_id=?", (player_id,))
        self.islem_ekle(f"Oyuncu pasife alındı: {ad}")

    def oyuncu_getir(self, player_id):
        return self.tek("SELECT * FROM Player WHERE player_id=?", (player_id,))

    def oyunculari_getir(self, arama="", durum="Tümü", elo_min=None, elo_max=None):
        sql, p = "SELECT * FROM Player WHERE 1=1", []
        if arama.strip():
            # SQLite LOWER Türkçe harfleri dönüştürmez; Python tarafında filtrelenir
            pass
        if durum in ("Aktif", "Pasif"):
            sql += " AND katilim_durumu=?"
            p.append(durum)
        if elo_min is not None:
            sql += " AND elo_puan>=?"
            p.append(elo_min)
        if elo_max is not None:
            sql += " AND elo_puan<=?"
            p.append(elo_max)
        sql += " ORDER BY player_id"
        satirlar = self.sorgu(sql, p)
        if arama.strip():
            a = turkce_kucuk(arama.strip())
            satirlar = [s for s in satirlar if a in turkce_kucuk(s["ad_soyad"])]
        return satirlar


def turkce_kucuk(metin):
    return metin.replace("I", "ı").replace("İ", "i").lower()
