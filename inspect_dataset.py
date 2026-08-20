from pathlib import Path
import random
from PIL import Image, ImageDraw

base = Path(r"dataset/archive (1)/RDD_SPLIT/train")

images_dir = base / "images"
labels_dir = base / "labels"

output_dir = Path("background_examples")
output_dir.mkdir(exist_ok=True)

image_files = list(images_dir.glob("*.jpg"))

unlabeled_images = []

for image_path in image_files:
    label_path = labels_dir / f"{image_path.stem}.txt"

    if not label_path.exists():
        unlabeled_images.append(image_path)

print("Total images:", len(image_files))
print("Images without labels:", len(unlabeled_images))

# Reproducible random sample
random.seed(42)

sample_size = min(12, len(unlabeled_images))
sample = random.sample(unlabeled_images, sample_size)

print("\nSaving examples:")

for i, image_path in enumerate(sample, start=1):

    image = Image.open(image_path).convert("RGB")

    # Add filename to the image
    draw = ImageDraw.Draw(image)
    draw.text(
        (10, 10),
        image_path.name,
        fill="red"
    )

    output_path = output_dir / f"{i:02d}_{image_path.name}"

    image.save(output_path)

    print(output_path)

print("\nFinished.")