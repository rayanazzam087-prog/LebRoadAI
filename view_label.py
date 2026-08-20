from pathlib import Path
from PIL import Image, ImageDraw

base = Path(r"dataset/archive (1)/RDD_SPLIT/train")
labels_dir = base / "labels"
images_dir = base / "images"

wanted_classes = {0, 1, 2, 3, 4}
found = set()

output_dir = Path("class_examples")
output_dir.mkdir(exist_ok=True)

for label_path in labels_dir.glob("*.txt"):

    lines = label_path.read_text().strip().splitlines()

    for line in lines:
        parts = line.split()

        if len(parts) != 5:
            continue

        class_id = int(parts[0])

        if class_id not in wanted_classes or class_id in found:
            continue

        image_path = images_dir / (label_path.stem + ".jpg")

        if not image_path.exists():
            continue

        image = Image.open(image_path).convert("RGB")
        draw = ImageDraw.Draw(image)

        width, height = image.size

        # Draw every object of THIS class in the image
        for object_line in lines:

            obj = object_line.split()

            if len(obj) != 5:
                continue

            obj_class = int(obj[0])

            if obj_class != class_id:
                continue

            x_center = float(obj[1])
            y_center = float(obj[2])
            box_width = float(obj[3])
            box_height = float(obj[4])

            x1 = (x_center - box_width / 2) * width
            y1 = (y_center - box_height / 2) * height
            x2 = (x_center + box_width / 2) * width
            y2 = (y_center + box_height / 2) * height

            draw.rectangle(
                [x1, y1, x2, y2],
                outline="red",
                width=4
            )

            draw.text(
                (x1, max(0, y1 - 20)),
                f"CLASS {class_id}",
                fill="red"
            )

        output_path = output_dir / f"class_{class_id}_{image_path.name}"

        image.save(output_path)

        print(
            f"Class {class_id}: "
            f"{image_path.name} -> {output_path}"
        )

        found.add(class_id)

        if found == wanted_classes:
            break

print("\nFinished.")
print("Classes found:", sorted(found))