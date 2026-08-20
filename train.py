"""
Training entry point.

Before running:
1. Convert/download RDD2022 in YOLO detection format.
2. Update the dataset YAML path below.
3. Train on a GPU environment (Colab/Kaggle recommended).
4. Copy the resulting best.pt into models/best.pt.
"""

from ultralytics import YOLO

DATA_YAML = "dataset/rdd2022.yaml"

# Current Ultralytics generation as of 2026.
# A nano model is a sensible first experiment for the project deadline.
model = YOLO("yolo26n.pt")

model.train(
    data=DATA_YAML,
    epochs=50,
    imgsz=640,
    batch=16,
    project="runs/lebroad",
    name="yolo26n_rdd2022",
)

metrics = model.val()
print(metrics)
