"""Maç modeli ve puan kuralları."""
from dataclasses import dataclass

GALIBIYET_PUANI = 1.0
BERABERLIK_PUANI = 0.5
MAGLUBIYET_PUANI = 0.0
BYE_PUANI = 1.0


def skor_coz(deger, ad="Skor"):
    """Kullanıcı girdisini doğrulayıp negatif olmayan tam sayıya çevirir."""
    if deger is None or str(deger).strip() == "":
        raise ValueError(f"{ad} boş bırakılamaz.")
    try:
        s = int(str(deger).strip())
    except ValueError:
        raise ValueError(f"{ad} tam sayı olmalıdır.")
    if s < 0:
        raise ValueError(f"{ad} negatif olamaz.")
    if s > 999:
        raise ValueError(f"{ad} çok büyük (en fazla 999).")
    return s


@dataclass
class Mac:
    """İki oyuncu arasındaki eşleşmeyi, skorları ve maç durumunu yönetir."""
    oyuncu1_id: int
    oyuncu2_id: int | None
    masa_no: int = 1
    round_id: int | None = None
    tournament_id: int | None = None
    match_id: int | None = None
    skor1: int | None = None
    skor2: int | None = None
    kazanan_id: int | None = None
    durum: str = "Bekliyor"
    bye_durumu: int = 0

    @property
    def bye_mi(self):
        return self.oyuncu2_id is None or bool(self.bye_durumu)

    @property
    def tamamlandi(self):
        return self.durum == "Tamamlandı"

    def skor_ayarla(self, skor1, skor2):
        if self.bye_mi:
            raise ValueError("BYE maçına skor girilemez.")
        self.skor1 = skor_coz(skor1, "Birinci oyuncunun skoru")
        self.skor2 = skor_coz(skor2, "İkinci oyuncunun skoru")
        self.kazanan_id = self.kazanani_hesapla()
        self.durum = "Tamamlandı"

    def kazanani_hesapla(self):
        if self.bye_mi:
            return self.oyuncu1_id
        if self.skor1 is None or self.skor2 is None:
            return None
        if self.skor1 > self.skor2:
            return self.oyuncu1_id
        if self.skor2 > self.skor1:
            return self.oyuncu2_id
        return None  # beraberlik

    def puanlar(self):
        """(oyuncu1 puanı, oyuncu2 puanı) döndürür."""
        if self.bye_mi:
            return BYE_PUANI, None
        if not self.tamamlandi:
            return 0.0, 0.0
        if self.skor1 > self.skor2:
            return GALIBIYET_PUANI, MAGLUBIYET_PUANI
        if self.skor1 < self.skor2:
            return MAGLUBIYET_PUANI, GALIBIYET_PUANI
        return BERABERLIK_PUANI, BERABERLIK_PUANI

    @classmethod
    def satirdan(cls, s: dict):
        return cls(oyuncu1_id=s["oyuncu1_id"], oyuncu2_id=s["oyuncu2_id"], masa_no=s["masa_no"],
                   round_id=s["round_id"], tournament_id=s["tournament_id"], match_id=s["match_id"],
                   skor1=s["skor1"], skor2=s["skor2"], kazanan_id=s["kazanan_id"], durum=s["durum"],
                   bye_durumu=s["bye_durumu"])
