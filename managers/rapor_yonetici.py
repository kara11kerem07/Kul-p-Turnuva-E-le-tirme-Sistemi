"""CSV (Pandas) ve PDF (ReportLab) raporları."""
import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)


class RaporHatasi(Exception):
    pass


def _turkce_font():
    """Türkçe karakter destekleyen bir TTF font kaydeder ve adını döndürür."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    adaylar = [
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
        ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]
    try:  # matplotlib ile gelen DejaVu her platformda vardır
        import matplotlib
        d = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
        adaylar.append((str(d / "DejaVuSans.ttf"), str(d / "DejaVuSans-Bold.ttf")))
    except Exception:
        pass
    for normal, kalin in adaylar:
        if Path(normal).exists():
            pdfmetrics.registerFont(TTFont("TRFont", normal))
            pdfmetrics.registerFont(TTFont("TRFont-Bold", kalin if Path(kalin).exists() else normal))
            return "TRFont", "TRFont-Bold"
    raise RaporHatasi("Türkçe karakter destekli font bulunamadı.")


class RaporYoneticisi:
    def __init__(self, db, turnuva_yonetici):
        self.db = db
        self.ty = turnuva_yonetici

    # ------------------------------------------------------------ veri çerçeveleri
    def oyuncular_df(self):
        r = self.db.oyunculari_getir()
        return pd.DataFrame([{"ID": o["player_id"], "Ad Soyad": o["ad_soyad"], "Kulüp No": o["kulup_no"],
                              "ELO": o["elo_puan"], "Durum": o["katilim_durumu"], "Kayıt Tarihi": o["kayit_tarihi"]}
                             for o in r], columns=["ID", "Ad Soyad", "Kulüp No", "ELO", "Durum", "Kayıt Tarihi"])

    def turnuvalar_df(self):
        r = self.ty.turnuvalari_getir(arsiv_dahil=True)
        return pd.DataFrame([{"ID": t["tournament_id"], "Turnuva": t["turnuva_adi"], "Tür": t["turnuva_turu"],
                              "Başlangıç": t["baslangic_tarihi"], "Planlanan Tur": t["toplam_tur"],
                              "Oynanan Tur": t["tur_sayisi"], "Oyuncu": t["oyuncu_sayisi"], "Durum": t["durum"],
                              "Arşiv": "Evet" if t["arsiv"] else "Hayır"} for t in r])

    def maclar_df(self, tid):
        r = self.ty.maclari_getir(tid)
        return pd.DataFrame([{"Tur": m["tur_no"], "Masa": m["masa_no"], "Oyuncu 1": m["ad1"],
                              "Skor 1": "" if m["skor1"] is None else m["skor1"],
                              "Skor 2": "" if m["skor2"] is None else m["skor2"],
                              "Oyuncu 2": m["ad2"] or "BYE", "Durum": m["durum"]} for m in r],
                            columns=["Tur", "Masa", "Oyuncu 1", "Skor 1", "Skor 2", "Oyuncu 2", "Durum"])

    def siralama_df(self, tid):
        r = self.ty.siralama.siralama_getir(tid)
        return pd.DataFrame([{"Sıra": s["sira"], "Oyuncu": s["ad_soyad"], "Oynanan Maç": s["oynanan_mac"],
                              "Galibiyet": s["galibiyet"], "Beraberlik": s["beraberlik"],
                              "Mağlubiyet": s["maglubiyet"], "Toplam Puan": s["toplam_puan"],
                              "Averaj": s["averaj"], "ELO": s["elo_puan"]} for s in r],
                            columns=["Sıra", "Oyuncu", "Oynanan Maç", "Galibiyet", "Beraberlik", "Mağlubiyet",
                                     "Toplam Puan", "Averaj", "ELO"])

    def istatistik_df(self, tid):
        r = self.ty.siralama.siralama_getir(tid)
        return pd.DataFrame([{"Oyuncu": s["ad_soyad"], "Oynanan Maç": s["oynanan_mac"],
                              "Galibiyet Oranı (%)": round(s["galibiyet"] / s["oynanan_mac"] * 100, 1)
                              if s["oynanan_mac"] else 0.0,
                              "Puan / Maç": round(s["toplam_puan"] / s["oynanan_mac"], 2) if s["oynanan_mac"] else 0.0,
                              "Averaj": s["averaj"]} for s in r])

    # ------------------------------------------------------------ CSV
    def csv_kaydet(self, df: pd.DataFrame, yol):
        try:
            Path(yol).parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(yol, index=False, encoding="utf-8-sig", sep=";")  # Excel'de Türkçe düzgün açılır
        except OSError as e:
            log.exception("CSV kaydetme hatası")
            raise RaporHatasi(f"CSV dosyası kaydedilemedi: {e}") from e
        self.db.islem_ekle(f"CSV dışa aktarıldı: {Path(yol).name}")
        return str(yol)

    # ------------------------------------------------------------ PDF
    def pdf_olustur(self, tid, yol):
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import ParagraphStyle
            from reportlab.lib.units import cm
            from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

            font, kalin = _turkce_font()
            t = self.ty.turnuva_getir(tid)
            sira = self.siralama_df(tid)
            ist = self.istatistik_df(tid)
            tur_sayisi = len(self.ty.turlari_getir(tid))
            tamam = self.db.deger("SELECT COUNT(*) FROM Match WHERE tournament_id=? AND durum='Tamamlandı' "
                                  "AND bye_durumu=0", (tid,))
            baslik = ParagraphStyle("b", fontName=kalin, fontSize=18, textColor=colors.HexColor("#172B4D"),
                                    spaceAfter=6)
            alt = ParagraphStyle("a", fontName=kalin, fontSize=13, textColor=colors.HexColor("#2563EB"),
                                 spaceBefore=12, spaceAfter=6)
            normal = ParagraphStyle("n", fontName=font, fontSize=10, leading=14)

            def tablo(df, genislik):
                veri = [list(df.columns)] + [[str(v) for v in r] for r in df.itertuples(index=False)]
                tb = Table(veri, colWidths=genislik, repeatRows=1)
                stil = [("FONTNAME", (0, 0), (-1, -1), font), ("FONTNAME", (0, 0), (-1, 0), kalin),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#172B4D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F6FA")]),
                        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CBD5E1")),
                        ("ALIGN", (2, 1), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
                for i, renk in enumerate(["#FDE68A", "#E5E7EB", "#FED7AA"], 1):
                    if genislik is sira_g and i < len(veri):
                        stil.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor(renk)))
                tb.setStyle(TableStyle(stil))
                return tb

            sira_g = [1.1 * cm, 4.4 * cm, 1.9 * cm, 1.7 * cm, 1.9 * cm, 1.9 * cm, 1.9 * cm, 1.5 * cm, 1.4 * cm]
            doc = SimpleDocTemplate(str(yol), pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                                    topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=t.turnuva_adi)
            ogeler = [Paragraph("Kulüp Turnuva Eşleştirme Sistemi – Turnuva Raporu", baslik),
                      Paragraph(f"<b>Turnuva:</b> {t.turnuva_adi}", normal),
                      Paragraph(f"<b>Tür:</b> {t.turnuva_turu} &nbsp;&nbsp; <b>Durum:</b> {t.durum}", normal),
                      Paragraph(f"<b>Turnuva tarihi:</b> {t.baslangic_tarihi}", normal),
                      Paragraph(f"<b>Oyuncu sayısı:</b> {len(sira)} &nbsp;&nbsp; <b>Oynanan tur:</b> {tur_sayisi} / "
                                f"{t.toplam_tur} &nbsp;&nbsp; <b>Tamamlanan maç:</b> {tamam}", normal),
                      Paragraph("Final Sıralaması" if t.durum == "Tamamlandı" else "Güncel Sıralama", alt),
                      tablo(sira, sira_g),
                      Paragraph("Oyuncu İstatistikleri", alt),
                      tablo(ist, [5.5 * cm, 2.8 * cm, 3.6 * cm, 2.8 * cm, 2.4 * cm]),
                      Spacer(1, 12),
                      Paragraph("Puanlama: Galibiyet 1 · Beraberlik 0,5 · Mağlubiyet 0 · BYE 1. "
                                "Sıralama önceliği: Puan › Averaj › Galibiyet › ELO.", normal)]
            Path(yol).parent.mkdir(parents=True, exist_ok=True)
            doc.build(ogeler)
        except RaporHatasi:
            raise
        except Exception as e:
            log.exception("PDF oluşturma hatası")
            raise RaporHatasi(f"PDF oluşturulamadı: {e}") from e
        self.db.islem_ekle(f"PDF raporu oluşturuldu: {Path(yol).name}")
        return str(yol)
