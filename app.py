import streamlit as st

from src import tampilan as t
from src.kueri import LATIHAN, MODEL, NAMA, PUTARAN, ROOT

CODE_OCEAN_URL = "https://doi.org/10.24433/CO.5044491.v1"

st.set_page_config(page_title="LiniPilah: klasifikasi sampah TrashNet", page_icon=str(ROOT / "aset" / "ikon.svg"), layout="wide")
t.gaya()
st.logo(str(ROOT / "aset" / "logo.svg"), size="large", icon_image=str(ROOT / "aset" / "ikon.svg"))


def klasifikasi():
    from halaman import klasifikasi as h

    h.tampil()


def ringkasan():
    from halaman import ringkasan as h

    h.tampil(pilihan, HALAMAN["Foto yang salah"][0])


def foto():
    from halaman import foto as h

    h.tampil(pilihan)


def pasangan():
    from halaman import pasangan as h

    h.tampil(pilihan)


def pelatihan():
    from halaman import pelatihan as h

    h.tampil(pilihan, HALAMAN["Lini pilah"][0])


def foto_latih():
    from halaman import foto_latih as h

    h.tampil(pilihan)


def data():
    from halaman import data as h

    h.tampil(pilihan)


DAFTAR = [("Klasifikasi foto", klasifikasi, ":material/photo_camera:", "Unggah foto sampah, model menebak jenisnya"),
          ("Lini pilah", ringkasan, ":material/conveyor_belt:", "Berapa sampah yang masuk bak yang salah"),
          ("Foto yang salah", foto, ":material/image_search:", "Foto mana yang mengecoh model"),
          ("Pasangan tertukar", pasangan, ":material/swap_horiz:", "Sampah apa yang paling sering saling tertukar"),
          ("60 pelatihan", pelatihan, ":material/scatter_plot:", "Apakah menambah foto latihan membantu"),
          ("Foto latih", foto_latih, ":material/inventory_2:", "Apakah jenis yang fotonya sedikit paling sulit dikenali"),
          ("Data dan batasan", data, ":material/table_rows:", "Tabel, unduhan, sumber, dan yang perlu diwaspadai")]
HALAMAN = {n: (st.Page(f, title=n, icon=i, url_path=n.lower().replace(" ", "-"), default=n == "Klasifikasi foto"), k) for n, f, i, k in DAFTAR}
menu = st.navigation([p for p, _ in HALAMAN.values()])
demo = menu.title == "Klasifikasi foto"

for kunci, awal in (("latihan", "s2a"), ("model", "m3"), ("putaran", 3), ("sorot", None), ("bergerak", True)):
    st.session_state[kunci] = st.session_state.get(kunci, awal)

with st.sidebar:
    if not demo:
        st.selectbox("Model", list(MODEL), format_func=MODEL.get, key="model")
        st.segmented_control("Putaran latihan", PUTARAN, key="putaran", required=True, width="stretch",
                             help="Setiap model dilatih lima kali dengan pembagian data latih yang berbeda (seed 0 sampai 4).")
        st.pills("Ikuti satu jenis", range(6), format_func=NAMA.__getitem__, key="sorot",
                 help="Menyorot satu jenis sampah di lini pilah dan di daftar foto.")

pilihan = {"latihan": "s2a", "model": "m3", "putaran": 3} if demo else {k: st.session_state[k] for k in ("latihan", "model", "putaran")}
pilihan |= {"sorot": st.session_state["sorot"], "ponsel": "Mobi" in (st.context.headers.get("User-Agent") or "")}
panggung = st.container()

with st.container(key="bilah"):
    kiri, kanan = st.columns([5, 6], vertical_alignment="bottom", gap="medium") if not demo else (st.container(), None)
    judul = kiri.container()
    if kanan:
        with kanan.container(key="latihan_pilih"):
            mini = st.container()
            pilihan["latihan"] = st.segmented_control("Cara latihan", list(LATIHAN), format_func=LATIHAN.get, key="latihan", required=True,
                                                      width="stretch", label_visibility="collapsed")
            mini.html(t.batang_mini(t.deret(pilihan["model"], "salah_bak"), pilihan["latihan"], pilihan["putaran"], 0, label=False))

ringkas = t.hasil().ringkas(pilihan["latihan"], pilihan["model"], pilihan["putaran"])
pilihan["bergerak"] = st.session_state["bergerak"]
kelas = t.suasana(ringkas["salah"])
label = ("" if demo else t.lencana(MODEL[pilihan["model"]]) + t.lencana(LATIHAN[pilihan["latihan"]]) + t.lencana(f"Putaran {pilihan['putaran']}")
         + t.lencana(f"{ringkas['salah']} salah bak", kelas))
judul.html(f'<h1 class="judul-halaman">{menu.title}</h1><p class="subjudul">{HALAMAN[menu.title][1]}</p><div>{label}</div>')
with panggung:
    t.adegan(ringkas["salah"], pilihan["bergerak"])

menu.run()

with st.sidebar:
    st.toggle("Latar bergerak", key="bergerak", help="Matikan kalau gerakannya mengganggu saat membaca.")

with st.container(key="kaki"):
    a, b, c = st.columns([4, 4, 3], gap="large")
    a.html("<h4>LiniPilah</h4><p>Hasil 60 pelatihan model klasifikasi sampah pada 379 foto uji TrashNet. "
           "Suryo Wisodono Prayogo, Universitas Muhammadiyah Malang.</p>")
    b.html("<h4>Arti latarnya</h4><p>Gunungan sampah setinggi jumlah foto yang salah bak pada pilihan sekarang. Langit bersih sampai 50 salah, "
           "berkabut 51 sampai 75, dan pekat di atas 75. Latar hanya ilustrasi.</p>")
    c.html('<h4>Sumber foto</h4><p><a href="https://github.com/garythung/trashnet" target="_blank">TrashNet</a> oleh Gary Thung dan Mindy Yang, lisensi MIT.</p>'
           + (f'<p><a href="{CODE_OCEAN_URL}" target="_blank">Kode dan data di Code Ocean</a></p>' if CODE_OCEAN_URL else ""))
