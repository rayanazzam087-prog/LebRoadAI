from pathlib import Path
from collections import defaultdict
import random
import shutil

# =========================
# CONFIG
# =========================

SOURCE_BASE = Path(r"dataset/archive (1)/RDD_SPLIT/train")
OUTPUT_BASE = Path(r"dataset/lebroad_split")

TRAIN_RATIO = 0.80
SEED = 42

CLASS_NAMES = {
    0: "Longitudinal Crack",
    1: "Transverse Crack",
    2: "Alligator Crack",
    3: "Other Corruption",
    4: "Pothole",
}

# =========================
# PATHS
# =========================

source_images = SOURCE_BASE / "images"
source_labels = SOURCE_BASE / "labels"

train_images_out = OUTPUT_BASE / "train" / "images"
train_labels_out = OUTPUT_BASE / "train" / "labels"

val_images_out = OUTPUT_BASE / "val" / "images"
val_labels_out = OUTPUT_BASE / "val" / "labels"

for folder in [
    train_images_out,
    train_labels_out,
    val_images_out,
    val_labels_out,
]:
    folder.mkdir(parents=True, exist_ok=True)

# =========================
# FIND LABELED IMAGES ONLY
# =========================

labeled_samples = []

for label_path in source_labels.glob("*.txt"):

    image_path = source_images / f"{label_path.stem}.jpg"

    if image_path.exists():
        labeled_samples.append((image_path, label_path))

print(f"Total labeled samples found: {len(labeled_samples)}")

# =========================
# SHUFFLE + SPLIT
# =========================

random.seed(SEED)
random.shuffle(labeled_samples)

split_index = int(len(labeled_samples) * TRAIN_RATIO)

train_samples = labeled_samples[:split_index]
val_samples = labeled_samples[split_index:]

print(f"Train samples: {len(train_samples)}")
print(f"Validation samples: {len(val_samples)}")

# =========================
# COPY FILES
# =========================

def copy_samples(samples, images_out, labels_out):

    for image_path, label_path in samples:

        shutil.copy2(
            image_path,
            images_out / image_path.name
        )

        shutil.copy2(
            label_path,
            labels_out / label_path.name
        )


print("\nCopying training files...")
copy_samples(
    train_samples,
    train_images_out,
    train_labels_out
)

print("Copying validation files...")
copy_samples(
    val_samples,
    val_images_out,
    val_labels_out
)

# =========================
# CLASS DISTRIBUTION CHECK
# =========================

def class_counts(samples):

    counts = defaultdict(int)

    for _, label_path in samples:

        with open(label_path, "r", encoding="utf-8") as f:

            for line in f:

                parts = line.strip().split()

                if len(parts) != 5:
                    continue

                class_id = int(parts[0])
                counts[class_id] += 1

    return counts


train_counts = class_counts(train_samples)
val_counts = class_counts(val_samples)

print("\nTRAIN CLASS COUNTS")

for class_id in range(5):
    print(
        f"{class_id} - {CLASS_NAMES[class_id]}: "
        f"{train_counts[class_id]}"
    )

print("\nVALIDATION CLASS COUNTS")

for class_id in range(5):
    print(
        f"{class_id} - {CLASS_NAMES[class_id]}: "
        f"{val_counts[class_id]}"
    )

print("\nSplit preparation complete.")
print(f"Output folder: {OUTPUT_BASE.resolve()}")