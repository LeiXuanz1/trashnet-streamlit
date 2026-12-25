from base64 import b64encode
from html import escape

import streamlit as st

from src import gambar, kueri
from src.kueri import LATIHAN, PUTARAN, ROOT, Hasil

MESIN, TINTA, MERAH, KUNING, ABU = "#1F5F56", "#17302C", "#D8371B", "#FFD23F", "#C9D5D1"
SUASANA = [(50, "bersih"), (75, "berkabut"), (float("inf"), "menumpuk")]
IKON = {
    "akurasi": '<circle cx="12" cy="12" r="9"/><path d="M8 12.300l2.700 2.700L16 9.500"/>',
    "f1": '<path d="M12 4v16M6 20h12M4 8h16M4 8l-2 6h5zM20 8l-2.500 6h5z"/>',
    "kaca": '<path d="M9 3h4v4c0 1.500 2 2.500 2 5v8H7v-8c0-2.500 2-3.500 2-5zM7 14h8M18 10v10"/>',
    "residu": '<path d="M5 7h14l-1.300 13H6.300zM3.500 7h17M9.500 7V4h5v3M10 11v5M14 11v5"/>',
}


@st.cache_resource(show_spinner=False)
def hasil():
    return Hasil()


@st.cache_data(max_entries=250, show_spinner=False)
def gambar_lini(latihan, model, putaran, sorot, ponsel):
    h = hasil()
    return gambar.lini_pilah(h.asli, h.tebakan[latihan, model, putaran], sorot, ponsel)


@st.cache_data(max_entries=50, show_spinner=False)
def deret(model, nama):
    return hasil().deret(model, getattr(kueri, nama))


@st.cache_data(show_spinner=False)
def semua_putaran():
    return hasil().semua_putaran()


def angka(v, desimal=0):
    return f"{v:,.{desimal}f}".translate(str.maketrans(",.", ".,")).replace("-", "−")


def tanda(v, desimal=0):
    return ("+" if v >= 0 else "") + angka(v, desimal)


def suasana(salah):
    return next(nama for batas, nama in SUASANA if salah <= batas)


def lencana(teks, kelas=""):
    return f'<span class="lencana {kelas}">{escape(teks)}</span>'


def kepala(judul, keterangan=""):
    st.html(f'<div class="kepala"><h3>{escape(judul)}</h3>' + (f"<p>{escape(keterangan)}</p>" if keterangan else "") + "</div>")


def svg(isi, kotak="0 0 24 24"):
    data = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{kotak}">{isi}</svg>'
    return f'<img src="data:image/svg+xml;base64,{b64encode(data.encode()).decode()}" alt="">'


def batang_mini(nilai, latihan, putaran, desimal=1, label=True, dasar=0.0):
    puncak = max(max(b) for b in nilai)
    isi = ""
    for s, baris in zip(LATIHAN, nilai):
        kelompok = "".join(
            f'<i class="{"kini" if s == latihan and k == putaran else "satu" if s == latihan else ""}" '
            f'title="{escape(LATIHAN[s])}, putaran {k}: {angka(v, desimal)}" '
            f'style="height:{max(4, 100 * (v - dasar) / (puncak - dasar)):.0f}%"></i>'
            for k, v in zip(PUTARAN, baris))
        isi += f'<div><div class="b">{kelompok}</div>' + (f"<small>{escape(LATIHAN[s].removeprefix("+ ").removeprefix("Foto ").removeprefix("Buatan ").capitalize() if s != "s2b" else "AI")}</small>" if label else "") + "</div>"
    return f'<div class="mini" role="img" aria-label="Dua puluh putaran, lima untuk tiap cara latihan">{isi}</div>'


def kartu_angka(kunci, nama, nilai, delta, mini, warna, bantuan):
    garis = f'<g fill="none" stroke="{TINTA}" stroke-width="1.700" stroke-linecap="round" stroke-linejoin="round">{IKON[kunci]}</g>'
    with st.container(key=f"kartu_angka_{kunci}", height="stretch"):
        st.html(f'<div class="ikon">{svg(garis)}</div>')
        st.metric(nama, nilai, delta and delta.replace("−", "-"), delta_color=warna, delta_description=delta and "dari foto asli", delta_arrow="off" if delta is None or warna == "off" else "auto", help=bantuan)
        st.html(mini)


def insight(kunci, judul, sorot, keterangan, bukti, artinya, batasan):
    with st.container(key=f"insight_{kunci}", height="stretch"):
        st.html(f'<div class="insight"><div><h3>{escape(judul)}</h3><strong>{escape(sorot)}</strong><small>{escape(keterangan)}</small></div>'
                f'<div><p>{escape(bukti)}</p><p><b>Artinya:</b> {escape(artinya)}</p><p class="batas">Batasan: {escape(batasan)}</p></div></div>')


def rapi(grafik):
    return grafik.configure_axis(labelColor=TINTA, titleColor=TINTA, labelFontSize=13, titleFontSize=13, titleFontWeight="normal",
                                 gridColor="#E3EAE8", domain=False, ticks=False).configure_legend(
        labelColor=TINTA, labelFontSize=13).configure_view(stroke=None).configure(background="transparent")


def adegan(salah, bergerak):
    s = suasana(salah)
    k = min(1.0, max(0.0, (salah - 30) / 92))
    burung = {"bersih": 1, "berkabut": 2, "menumpuk": 4}[s]
    isi = ('<i class="matahari"></i><i class="awan"></i><i class="awan a2"></i><i class="awan a3"></i>'
           + "".join(f'<i class="burung b{n}"></i>' for n in range(burung))
           + '<i class="gunung"></i><i class="tabir"></i><i class="tanah"></i><i class="truk"></i>')
    st.html(f'<style>.adegan{{--naik:{100 - 95 * k:.0f}%}}.adegan .tanah{{background-image:url(app/static/adegan/tanah_{s}.svg)}}'
            f'.adegan .awan{{background-image:url(app/static/adegan/awan_{s}.svg)}}</style>'
            f'<div class="adegan {s}{"" if bergerak else " diam"}" aria-hidden="true">{isi}</div>')


def ban_berjalan(y, bergerak):
    benda = "".join(f'<img src="app/static/benda/{b}.webp" alt="" style="--n:{n}">'
                    for n, b in enumerate(("cardboard", "glass", "metal", "paper", "plastic", "trash")))
    st.html(f'<div class="ban{"" if bergerak else " diam"}" style="--y:{y * 100:.2f}%" aria-hidden="true">{benda}</div>')


def gaya():
    st.html(f"<style>{(ROOT / 'aset' / 'gaya.css').read_text(encoding='utf-8')}</style>")
