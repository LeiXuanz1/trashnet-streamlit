# TrashNet Waste Image Classification (Streamlit demo)

Demo app for the study *Evaluating Classical and DCGAN-Based Data Augmentation for Enhanced
ResNet-50 Waste Image Classification on Imbalanced TrashNet* (Suryo Wisodono Prayogo,
Universitas Muhammadiyah Malang).

The app classifies a photo into the six TrashNet classes (cardboard, glass, metal, paper,
plastic, trash) with the proposed model: Enhanced ResNet-50 with partial ImageNet
initialization, trained with classical augmentation and oversampling (Scenario 2a, seed 2).
It shows the class probabilities and a Grad-CAM heat map.

| Fixed test set (379 images) | Value |
|---|---|
| Accuracy | 88.65% |
| Macro-F1 | 88.22% |
| Macro-AUC | 0.9845 |
| Mean of five seeds | accuracy 87.86 ± 2.63%, macro-F1 87.18 ± 2.40% |

Preprocessing is identical to training: OpenCV bilinear resize to 224 × 224 and ImageNet
normalization. The model was trained on single objects photographed on a white background,
so cluttered photos or objects outside the six classes can be misclassified.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Put the trained checkpoint at `models/s2a_m3_seed2.pt`, or set `MODEL_URL` in `app.py`
(or in Streamlit secrets) to a direct download link.

The sample images in `samples/` are from the TrashNet test split (Thung and Yang,
https://github.com/garythung/trashnet, MIT License).
