"""İsviçre Sistemi ve Lig Usulü eşleştirme algoritmaları (arayüzden ve veritabanından bağımsız)."""
from dataclasses import dataclass, field


@dataclass
class EslesmeSonucu:
    eslesmeler: list = field(default_factory=list)   # [(oyuncu1_id, oyuncu2_id), ...]
    bye: int | None = None
    uyarilar: list = field(default_factory=list)


class EslesmeYonetici:
    """Oyuncuları puan ve önceki maç geçmişine göre eşleştirir."""

    ARAMA_LIMITI = 300_000

    # ------------------------------------------------------------ İsviçre
    def isvicre_eslestir(self, oyuncular, gecmis=None, bye_alanlar=None):
        """
        oyuncular   : [{'id':..,'puan':..,'elo':..}, ...]
        gecmis      : {frozenset({a,b}), ...} daha önce oynamış çiftler
        bye_alanlar : {id, ...} daha önce BYE almış oyuncular
        """
        gecmis = set(gecmis or ())
        bye_alanlar = set(bye_alanlar or ())
        if len(oyuncular) < 2:
            raise ValueError("Eşleştirme için en az 2 aktif oyuncu gereklidir.")

        # 1) Puan (büyükten küçüğe), sonra ELO, sonra id ile sabit sıralama
        sirali = sorted(oyuncular, key=lambda o: (-o["puan"], -o.get("elo", 0), o["id"]))
        idler = [o["id"] for o in sirali]
        sonuc = EslesmeSonucu()

        adaylar = [None]
        if len(idler) % 2 == 1:
            # BYE: daha önce BYE almamış en alttaki oyuncudan başlayarak dene
            adaylar = [i for i in reversed(idler) if i not in bye_alanlar]
            if not adaylar:
                adaylar = list(reversed(idler))
                sonuc.uyarilar.append("Tüm oyuncular daha önce BYE aldı; BYE en alttaki oyuncuya tekrar verildi.")

        for bye in adaylar:
            liste = [i for i in idler if i != bye]
            self._sayac = 0
            ciftler = self._geri_izle(liste, gecmis)
            if ciftler is not None:
                sonuc.eslesmeler, sonuc.bye = ciftler, bye
                return sonuc

        # 2) Tüm kısıtlar sağlanamadı: en az tekrar ile sıralı eşleştir ve kullanıcıya bildir
        bye = adaylar[0]
        liste = [i for i in idler if i != bye]
        ciftler, tekrarlar = self._en_az_tekrar(liste, gecmis)
        sonuc.eslesmeler, sonuc.bye = ciftler, bye
        sonuc.uyarilar.append(
            f"Daha önce karşılaşmamış olma kuralı tüm oyuncular için sağlanamadı; {tekrarlar} eşleşme "
            "tekrar karşılaşmadır. (Oyuncu sayısına göre tur sayısı fazla olabilir.)")
        return sonuc

    def _geri_izle(self, liste, gecmis):
        """Sıradaki ilk oyuncuyu puanca en yakın, daha önce oynamadığı rakiple eşleştirir; gerekirse geri döner."""
        if not liste:
            return []
        self._sayac += 1
        if self._sayac > self.ARAMA_LIMITI:
            return None
        ilk = liste[0]
        for j in range(1, len(liste)):
            rakip = liste[j]
            if frozenset((ilk, rakip)) in gecmis:
                continue
            kalan = self._geri_izle(liste[1:j] + liste[j + 1:], gecmis)
            if kalan is not None:
                return [(ilk, rakip)] + kalan
        return None

    @staticmethod
    def _en_az_tekrar(liste, gecmis):
        kalan, ciftler, tekrar = list(liste), [], 0
        while kalan:
            ilk = kalan.pop(0)
            j = next((k for k, r in enumerate(kalan) if frozenset((ilk, r)) not in gecmis), 0)
            rakip = kalan.pop(j)
            if frozenset((ilk, rakip)) in gecmis:
                tekrar += 1
            ciftler.append((ilk, rakip))
        return ciftler, tekrar

    # ------------------------------------------------------------ Lig (round-robin)
    @staticmethod
    def lig_tur_sayisi(oyuncu_sayisi):
        n = oyuncu_sayisi + (oyuncu_sayisi % 2)
        return max(n - 1, 1)

    def lig_eslestir(self, oyuncu_idler, tur_no):
        """Çember (circle) yöntemi ile her oyuncunun herkesle bir kez karşılaştığı fikstür."""
        idler = sorted(oyuncu_idler)
        if len(idler) < 2:
            raise ValueError("Eşleştirme için en az 2 aktif oyuncu gereklidir.")
        if len(idler) % 2:
            idler.append(None)
        n = len(idler)
        if not 1 <= tur_no <= n - 1:
            raise ValueError(f"Lig usulünde en fazla {n - 1} tur oynanabilir.")
        r = tur_no - 1
        dis = idler[1:]
        dis = dis[-r:] + dis[:-r] if r else dis
        sira = [idler[0]] + dis
        sonuc = EslesmeSonucu()
        for i in range(n // 2):
            a, b = sira[i], sira[n - 1 - i]
            if a is None or b is None:
                sonuc.bye = a if b is None else b
            else:
                sonuc.eslesmeler.append((a, b))
        return sonuc
