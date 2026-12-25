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

from src.kueri import NAMA
from src.model import EnhancedResNet50
from src.tampilan import angka, kepala, rapi

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "s2a_m3_seed2.pt"

CLASSES = ["cardboard", "glass", "metal", "paper", "plastic", "trash"]
LABEL_ID = dict(zip(CLASSES, NAMA))
IMG_SIZE = 224
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
LOW_CONF = 0.60

SAMPLES = [
    ("cardboard165.jpg", "cardboard"), ("glass296.jpg", "glass"), ("metal31.jpg", "metal"),
    ("paper22.jpg", "paper"), ("plastic366.jpg", "plastic"), ("trash36.jpg", "trash"),
    ("glass253.jpg", "glass"), ("metal244.jpg", "metal"),
]


@st.cache_resource(show_spinner="Memuat model…")
def load_model():
    if not MODEL_PATH.exists():
        return None
    state = torch.load(MODEL_PATH, map_location="cpu", weights_only=True)
    if isinstance(state, dict) and "model" in state and isinstance(state["model"], dict):
        state = state["model"]
    state = {k.removeprefix("module."): v for k, v in state.items()}
    model = EnhancedResNet50()
    model.load_state_dict(state, strict=True)
    model.eval()
    torch.set_num_threads(max(1, os.cpu_count() or 1))
    return model


def to_rgb(img: Image.Image) -> Image.Image:
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(bg, img)
    return img.convert("RGB")


def preprocess(rgb: np.ndarray) -> torch.Tensor:
    x = cv2.resize(rgb, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    x = (x - MEAN) / STD
    return torch.from_numpy(x.transpose(2, 0, 1)).unsqueeze(0)


def shrink(rgb: np.ndarray, side: int = 900) -> np.ndarray:
    k = side / max(rgb.shape[:2])
    if k >= 1:
        return rgb
    return cv2.resize(rgb, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)


@st.cache_data(ttl="1h", max_entries=100, show_spinner="Menebak…")
def predict(_model, rgb: np.ndarray, with_cam: bool):
    model = _model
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
    cam = F.interpolate(cam, size=shrink(rgb).shape[:2], mode="bilinear", align_corners=False)[0, 0]
    cam = cam.detach().numpy()
    cam = cam / cam.max() if cam.max() > 0 else cam
    return probs, cam


def overlay(rgb: np.ndarray, cam: np.ndarray) -> np.ndarray:
    heat = cv2.applyColorMap(np.uint8(255 * cam), cv2.COLORMAP_JET)
    heat = cv2.cvtColor(heat, cv2.COLOR_BGR2RGB)
    return cv2.addWeighted(rgb, 0.55, heat, 0.45, 0)


def prob_chart(probs: np.ndarray):
    df = pd.DataFrame({"Kelas": [LABEL_ID[c] for c in CLASSES],
                       "Probabilitas": probs * 100})
    df["Label"] = [angka(v, 1) + "%" for v in df["Probabilitas"]]
    df["Teratas"] = df["Probabilitas"] == df["Probabilitas"].max()
    order = df.sort_values("Probabilitas", ascending=False)["Kelas"].tolist()
    base = alt.Chart(df).encode(
        y=alt.Y("Kelas:N", sort=order, title=None, axis=alt.Axis(labelLimit=200)),
        x=alt.X("Probabilitas:Q", scale=alt.Scale(domain=[0, 115]), axis=None),
        tooltip=[alt.Tooltip("Kelas:N"), alt.Tooltip("Label:N", title="Probabilitas (%)")],
    )
    bars = base.mark_bar(cornerRadiusEnd=4, height=20).encode(
        color=alt.condition("datum.Teratas", alt.value("#1F5F56"), alt.value("#C9D5D1")))
    text = base.mark_text(align="left", dx=4, fontSize=14).encode(
        text="Label:N")
    return rapi(bars + text)


def show_result(model, img: Image.Image, title: str, true_label: str | None, with_cam: bool, key: str):
    rgb = np.array(to_rgb(img))
    probs, cam = predict(model, rgb, with_cam)
    rgb = shrink(rgb)
    cls = CLASSES[int(probs.argmax())]
    yakin = float(probs.max())
    left, right = st.columns(2)
    with left.container(key=f"kartu_foto_{key}", height="stretch"):
        if cam is not None:
            t1, t2 = st.tabs(["Foto", "Bagian yang dilihat model"])
            t1.image(rgb, caption=title, width="stretch", output_format="JPEG")
            t2.image(overlay(rgb, cam), width="stretch", output_format="JPEG", caption="Grad-CAM. Merah: bagian yang paling memengaruhi tebakan.")
        else:
            st.image(rgb, caption=title, width="stretch", output_format="JPEG")
    with right.container(key=f"kartu_hasil_{key}", height="stretch"):
        st.html(f'<div class="putusan"><img src="app/static/benda/{cls}.webp" alt=""><div><p>Masuk bak</p><h2>{LABEL_ID[cls]}</h2>'
                f'<p>Model {angka(yakin * 100, 1)}% yakin</p></div></div>')
        if true_label is not None:
            if true_label == cls:
                st.success(f"Benar. Foto ini memang {LABEL_ID[true_label].lower()}.", icon=":material/check_circle:")
            else:
                st.error(f"Salah bak. Foto ini sebenarnya {LABEL_ID[true_label].lower()}.", icon=":material/cancel:")
        if yakin < LOW_CONF:
            st.warning("Keyakinannya di bawah 60%. Jangan langsung dipercaya, coba foto ulang dengan latar polos.", icon=":material/warning:")
        st.altair_chart(prob_chart(probs), width="stretch", height=230)
    return cls, yakin


def tampil():
    with st.sidebar:
        with_cam = st.toggle("Tunjukkan bagian yang dilihat model", value=True, help="Peta panas Grad-CAM. Matikan supaya tebakan lebih cepat.")
    model = load_model()
    if model is None:
        with st.container(key="kartu_model"):
            kepala("File model belum ada")
            st.markdown("Salin `s2a_m3_seed2.pt` ke folder `models/`, lalu muat ulang halaman ini. Langkahnya ada di `PANDUAN_DEPLOY.md`. "
                        "Halaman lain tetap bisa dibuka.")
        return
    with st.container(key="kartu_sumber"):
        mode = st.segmented_control("Ambil foto dari", ["Contoh", "Unggah", "Kamera"], default="Contoh", required=True, key="sumber")
        files, shot, pick = [], None, 0
        if mode == "Contoh":
            pick = st.pills("Contoh data uji, tidak pernah dipakai saat pelatihan", range(len(SAMPLES)), default=0, required=True, key="contoh",
                            format_func=lambda i: LABEL_ID[SAMPLES[i][1]] + (" yang sulit" if i > 5 else ""))
        elif mode == "Unggah":
            files = st.file_uploader("Satu atau beberapa foto. Paling baik satu benda di atas latar polos dan terang.",
                                     type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
        else:
            shot = st.camera_input("Ambil foto sampah")
    if mode == "Contoh":
        fn, lbl = SAMPLES[pick]
        show_result(model, Image.open(ROOT / "samples" / fn), fn, lbl, with_cam, "contoh")
    elif shot is not None:
        show_result(model, Image.open(shot), "Foto kamera", None, with_cam, "kamera")
    rows = []
    for n, f in enumerate(files or []):
        try:
            img = Image.open(f)
            img.load()
        except Exception:
            with st.container(key=f"kartu_rusak_{n}"):
                st.error(f"{f.name} tidak bisa dibaca sebagai gambar. Simpan ulang sebagai JPG atau PNG, lalu unggah lagi.")
            continue
        cls, p = show_result(model, img, f.name, None, with_cam, f"unggah_{n}")
        rows.append({"Foto": f.name, "Masuk bak": LABEL_ID[cls], "Yakin (%)": angka(p * 100, 1)})
    if len(rows) > 1:
        with st.container(key="kartu_rekap"):
            kepala(f"Rekap {len(rows)} foto")
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    with st.container(key="kartu_tentang"):
        a, b, c = st.columns(3, gap="large")
        a.markdown("**Modelnya**  \nEnhanced ResNet-50 (Li dkk., 2025) dengan bobot awal ImageNet parsial, 13,5 juta parameter, dilatih dengan foto asli dan salinannya (Skenario 2a, seed 2).")
        b.markdown("**Kemampuannya**  \nPada 379 foto uji: akurasi 88,65%, macro-F1 88,22%, macro-AUC 0,9845. Rata-rata lima seed: akurasi 87,86 ± 2,63%.")
        c.markdown("**Batasnya**  \nDilatih dengan foto satu benda di atas latar polos. Latar ramai, banyak benda, atau sampah di luar enam jenis bisa salah ditebak.")
