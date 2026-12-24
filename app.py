"""Streamlit demo: klasifikasi citra sampah TrashNet dengan Enhanced ResNet-50.

Model: Enhanced ResNet-50 dengan inisialisasi ImageNet parsial (Model 3), dilatih pada
Skenario 2a (augmentasi klasik + oversampling), seed 2 (seed median).
Prapemrosesan sama dengan pelatihan: resize 224 x 224 (OpenCV, bilinear), normalisasi ImageNet.
"""
import os
from pathlib import Path

import altair as alt
import cv2
import numpy as np
import pandas as pd
import streamlit as st
import torch
import torch.nn.functional as F
from PIL import Image, ImageOps

from trashnet_models import EnhancedResNet50

ROOT = Path(__file__).parent
MODEL_PATH = ROOT / "models" / "s2a_m3_seed2.pt"
# Jika file model tidak ada di repo (terlalu besar untuk upload lewat web GitHub),
# isi tautan unduhan langsung dari GitHub Release di sini atau di Streamlit secrets (MODEL_URL).
MODEL_URL = ""
CODE_OCEAN_URL = ""  # isi tautan/DOI capsule Code Ocean jika sudah terbit

CLASSES = ["cardboard", "glass", "metal", "paper", "plastic", "trash"]
LABEL_ID = {"cardboard": "Kardus", "glass": "Kaca", "metal": "Logam",
            "paper": "Kertas", "plastic": "Plastik", "trash": "Residu"}
IMG_SIZE = 224
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
LOW_CONF = 0.60

SAMPLES = [  # nama berkas uji TrashNet, label asli
    ("cardboard165.jpg", "cardboard"), ("glass296.jpg", "glass"), ("metal31.jpg", "metal"),
    ("paper22.jpg", "paper"), ("plastic366.jpg", "plastic"), ("trash36.jpg", "trash"),
    ("glass253.jpg", "glass"), ("metal244.jpg", "metal"),
]

st.set_page_config(page_title="Klasifikasi Sampah TrashNet", page_icon="♻️", layout="wide")


# ---------------------------------------------------------------- model
def _model_url():
    try:
        return st.secrets.get("MODEL_URL", MODEL_URL)
    except Exception:
        return os.environ.get("MODEL_URL", MODEL_URL)


@st.cache_resource(show_spinner="Memuat model…")
def load_model():
    if not MODEL_PATH.exists():
        url = _model_url()
        if not url:
            return None
        MODEL_PATH.parent.mkdir(exist_ok=True)
        torch.hub.download_url_to_file(url, str(MODEL_PATH), progress=False)
    state = torch.load(MODEL_PATH, map_location="cpu", weights_only=True)
    if isinstance(state, dict) and "model" in state and isinstance(state["model"], dict):
        state = state["model"]
    state = {k.removeprefix("module."): v for k, v in state.items()}
    model = EnhancedResNet50()
    model.load_state_dict(state, strict=True)
    model.eval()
    torch.set_num_threads(max(1, os.cpu_count() or 1))
    return model


# ---------------------------------------------------------------- preprocessing
def to_rgb(img: Image.Image) -> Image.Image:
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))  # latar putih seperti TrashNet
        img = Image.alpha_composite(bg, img)
    return img.convert("RGB")


def preprocess(rgb: np.ndarray) -> torch.Tensor:
    """Sama dengan pelatihan: resize 224 x 224 (bilinear), skala 0-1, normalisasi ImageNet."""
    x = cv2.resize(rgb, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    x = (x - MEAN) / STD
    return torch.from_numpy(x.transpose(2, 0, 1)).unsqueeze(0)


def predict(model, rgb: np.ndarray, with_cam: bool):
    x = preprocess(rgb)
    if not with_cam:
        with torch.no_grad():
            return torch.softmax(model(x), 1)[0].numpy(), None
    feats = model.features(x)
    feats.retain_grad()
    logits = model.fc(torch.flatten(model.avgpool(feats), 1))
    probs = torch.softmax(logits, 1)[0].detach().numpy()
    model.zero_grad()
    logits[0, int(probs.argmax())].backward()
    w = feats.grad.mean(dim=(2, 3), keepdim=True)
    cam = F.relu((w * feats).sum(1, keepdim=True))
    cam = F.interpolate(cam, size=rgb.shape[:2], mode="bilinear", align_corners=False)[0, 0]
    cam = cam.detach().numpy()
    cam = cam / cam.max() if cam.max() > 0 else cam
    return probs, cam


def overlay(rgb: np.ndarray, cam: np.ndarray) -> np.ndarray:
    heat = cv2.applyColorMap(np.uint8(255 * cam), cv2.COLORMAP_JET)
    heat = cv2.cvtColor(heat, cv2.COLOR_BGR2RGB)
    return cv2.addWeighted(rgb, 0.55, heat, 0.45, 0)


# ---------------------------------------------------------------- UI helpers
def idn(v: float, nd: int = 2) -> str:
    """Angka desimal dengan koma (format Indonesia)."""
    return f"{v:.{nd}f}".replace(".", ",")


def prob_chart(probs: np.ndarray):
    df = pd.DataFrame({"Kelas": [f"{LABEL_ID[c]} · {c}" for c in CLASSES],
                       "Probabilitas": probs * 100})
    df["Label"] = [idn(v, 1) for v in df["Probabilitas"]]
    df["Teratas"] = df["Probabilitas"] == df["Probabilitas"].max()
    order = df.sort_values("Probabilitas", ascending=False)["Kelas"].tolist()
    base = alt.Chart(df).encode(
        y=alt.Y("Kelas:N", sort=order, title=None, axis=alt.Axis(labelLimit=200)),
        x=alt.X("Probabilitas:Q", scale=alt.Scale(domain=[0, 100]), title="Probabilitas (%)",
                axis=alt.Axis(grid=False, tickCount=5)),
        tooltip=[alt.Tooltip("Kelas:N"), alt.Tooltip("Label:N", title="Probabilitas (%)")],
    )
    bars = base.mark_bar(cornerRadiusEnd=4, height=18).encode(
        color=alt.condition("datum.Teratas", alt.value("#2E7D5B"), alt.value("#A9C9B8")))
    text = base.mark_text(align="left", dx=4, fontSize=12).encode(
        text="Label:N")
    return (bars + text).properties(height=230)


def show_result(model, img: Image.Image, title: str, true_label: str | None, with_cam: bool):
    rgb = np.array(to_rgb(img))
    probs, cam = predict(model, rgb, with_cam)
    top = int(probs.argmax())
    cls = CLASSES[top]
    left, right = st.columns([1, 1.15], gap="large")
    with left:
        if cam is not None:
            t1, t2 = st.tabs(["Citra", "Grad-CAM"])
            t1.image(rgb, caption=title, use_container_width=True)
            t2.image(overlay(rgb, cam), use_container_width=True,
                     caption="Area merah = bagian citra yang paling memengaruhi prediksi")
        else:
            st.image(rgb, caption=title, use_container_width=True)
    with right:
        st.markdown(f"### {LABEL_ID[cls]}  \n`{cls}` · keyakinan **{idn(probs[top] * 100, 1)}%**")
        if true_label is not None:
            if true_label == cls:
                st.success(f"Benar. Label asli: {LABEL_ID[true_label]} ({true_label})")
            else:
                st.error(f"Salah. Label asli: {LABEL_ID[true_label]} ({true_label})")
        if probs[top] < LOW_CONF:
            st.warning("Model kurang yakin (< 60%). Hasil sebaiknya tidak dipakai begitu saja.")
        st.altair_chart(prob_chart(probs), use_container_width=True)
    return cls, float(probs[top])


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Tentang model")
    st.markdown(
        "**Enhanced ResNet-50** (Li dkk., 2025) dengan inisialisasi ImageNet parsial, "
        "dilatih pada TrashNet dengan **augmentasi klasik + oversampling** "
        "(Skenario 2a, seed 2)."
    )
    st.markdown("**Hasil pada 379 citra uji tetap**")
    c1, c2 = st.columns(2)
    c1.metric("Akurasi", "88,65%")
    c2.metric("Macro-F1", "88,22%")
    c1.metric("Macro-AUC", "0,9845")
    c2.metric("Parameter", "13,5 jt")
    st.caption("Rata-rata lima seed: akurasi 87,86 ± 2,63%, macro-F1 87,18 ± 2,40%.")
    st.divider()
    with_cam = st.toggle("Tampilkan Grad-CAM", value=True,
                         help="Peta panas bagian citra yang paling memengaruhi keputusan model.")
    st.divider()
    st.markdown("**Batasan**")
    st.caption(
        "Model dilatih dengan foto TrashNet: satu objek di atas latar putih. Foto dengan "
        "latar ramai, beberapa objek, atau jenis sampah di luar enam kelas dapat salah diklasifikasi."
    )
    if CODE_OCEAN_URL:
        st.markdown(f"[Capsule Code Ocean]({CODE_OCEAN_URL})")
    st.caption("Suryo Wisodono Prayogo · Universitas Muhammadiyah Malang")

# ---------------------------------------------------------------- main
st.title("♻️ Klasifikasi Citra Sampah")
st.caption("Enam kelas TrashNet: kardus, kaca, logam, kertas, plastik, dan residu.")

model = load_model()
if model is None:
    st.error(
        "File model belum ada. Letakkan `s2a_m3_seed2.pt` di folder `models/`, "
        "atau isi `MODEL_URL` dengan tautan unduhan GitHub Release (lihat PANDUAN_DEPLOY.md)."
    )
    st.stop()

tab_pred, tab_res = st.tabs(["Klasifikasi", "Hasil penelitian"])

with tab_pred:
    mode = st.radio("Sumber citra", ["Contoh data uji", "Unggah foto", "Kamera"], horizontal=True)

    if mode == "Contoh data uji":
        st.caption("Citra dari data uji TrashNet yang tidak pernah dipakai saat pelatihan. "
                   "Dua contoh terakhir adalah kesalahan model yang dibahas di artikel.")
        names = [f"{LABEL_ID[lbl]} · {fn}" for fn, lbl in SAMPLES]
        pick = st.selectbox("Pilih contoh", range(len(SAMPLES)), format_func=lambda i: names[i])
        thumbs = st.columns(len(SAMPLES))
        for i, (fn, _) in enumerate(SAMPLES):
            thumbs[i].image(str(ROOT / "samples" / fn), use_container_width=True)
        st.divider()
        fn, lbl = SAMPLES[pick]
        show_result(model, Image.open(ROOT / "samples" / fn), fn, lbl, with_cam)

    elif mode == "Unggah foto":
        files = st.file_uploader("Unggah satu atau beberapa foto (JPG/PNG)",
                                 type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
        if files:
            rows = []
            for f in files:
                try:
                    img = Image.open(f)
                    img.load()
                except Exception:
                    st.error(f"{f.name}: berkas tidak bisa dibaca sebagai gambar.")
                    continue
                with st.container(border=True):
                    cls, p = show_result(model, img, f.name, None, with_cam)
                rows.append({"Berkas": f.name, "Prediksi": f"{LABEL_ID[cls]} ({cls})",
                             "Keyakinan (%)": idn(p * 100, 1)})
            if len(rows) > 1:
                st.subheader("Ringkasan")
                st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        else:
            st.info("Untuk hasil terbaik, foto satu objek di atas latar polos berwarna terang.")

    else:
        shot = st.camera_input("Ambil foto sampah")
        if shot is not None:
            show_result(model, Image.open(shot), "Foto kamera", None, with_cam)

with tab_res:
    st.subheader("Perbandingan skenario (macro-F1 rata-rata lima seed, %)")
    res = pd.DataFrame(
        {"Skenario": ["1 · Data asli", "2a · Augmentasi klasik", "2b · Citra sintetis DCGAN",
                      "3 · CLAHE + Gaussian"],
         "ResNet-50": [76.38, 83.63, 83.45, 84.94],
         "Enhanced ResNet-50": [72.65, 86.26, 86.16, 85.27],
         "Enhanced ResNet-50 + ImageNet parsial": [75.96, 87.18, 86.77, 85.65]})
    st.dataframe(res.style.format(idn, subset=res.columns[1:]).highlight_max(
        subset=res.columns[1:], axis=None, props="font-weight:bold"),
        hide_index=True, use_container_width=True)
    st.markdown(
        "- Augmentasi klasik menaikkan macro-F1 secara signifikan pada ketiga model "
        "(+7,25, +13,61, dan +11,22 poin; p terkoreksi < 0,05).\n"
        "- Mengganti salinan oversampling dengan citra DCGAN tidak memberi perbedaan signifikan "
        "(−0,10 sampai −0,41 poin).\n"
        "- CLAHE + Gaussian juga tidak signifikan (−1,53 sampai +1,31 poin)."
    )
    st.subheader("Kinerja per kelas model ini (seed 2)")
    pc = pd.DataFrame(
        {"Kelas": CLASSES,
         "Precision (%)": [96.43, 85.33, 81.54, 86.60, 95.52, 89.47],
         "Recall (%)": [90.00, 85.33, 85.48, 94.38, 88.89, 80.95],
         "F1 (%)": [93.10, 85.33, 83.46, 90.32, 92.09, 85.00],
         "Jumlah citra uji": [60, 75, 62, 89, 72, 21]})
    st.dataframe(pc.style.format(idn, subset=pc.columns[1:4]), hide_index=True, use_container_width=True)
    st.caption("Kesalahan terbanyak terjadi antara kaca dan logam (12 citra), "
               "dua bahan yang sama-sama memantulkan cahaya.")
