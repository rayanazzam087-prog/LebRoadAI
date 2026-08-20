from pathlib import Path
from collections import Counter

from ultralytics import YOLO


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "best.pt"

CLASS_NAMES = {
    0: "Longitudinal Crack",
    1: "Transverse Crack",
    2: "Alligator Crack",
    3: "Other Corruption",
    4: "Pothole",
}


if MODEL_PATH.exists():
    model = YOLO(str(MODEL_PATH))
else:
    model = None


def analyze_road_image(
    image_path: str,
    confidence_threshold: float = 0.25,
):
    """
    Run the trained LebRoad YOLO model on a road image.
    """

    if model is None:
        return {
            "model_ready": False,
            "detections": [],
            "summary": "Trained model not found.",
            "annotated_image": None,
        }

    results = model.predict(
        source=str(image_path),
        imgsz=512,
        conf=confidence_threshold,
        verbose=False,
    )

    result = results[0]

    detections = []

    image_height, image_width = result.orig_shape

    image_area = max(
        1,
        image_height * image_width,
    )

    if result.boxes is not None:

        for box in result.boxes:

            class_id = int(
                box.cls.item()
            )

            confidence = float(
                box.conf.item()
            )

            x1, y1, x2, y2 = [
                float(value)
                for value
                in box.xyxy[0].tolist()
            ]

            box_width = max(
                0.0,
                x2 - x1,
            )

            box_height = max(
                0.0,
                y2 - y1,
            )

            box_area = (
                box_width
                * box_height
            )

            area_ratio = (
                box_area
                / image_area
            )

            detections.append(
                {
                    "class_id": class_id,

                    "class_name":
                        CLASS_NAMES.get(
                            class_id,
                            f"Class {class_id}",
                        ),

                    "confidence":
                        confidence,

                    "bbox":
                        [
                            x1,
                            y1,
                            x2,
                            y2,
                        ],

                    "area_ratio":
                        area_ratio,
                }
            )

    counts = Counter(
        detection["class_name"]
        for detection
        in detections
    )

    if counts:

        summary = ", ".join(
            f"{name}: {count}"
            for name, count
            in counts.items()
        )

    else:

        summary = (
            "No supported road damage detected"
        )

    annotated_image = (
        result.plot()
    )

    return {
        "model_ready":
            True,

        "detections":
            detections,

        "summary":
            summary,

        "annotated_image":
            annotated_image,
    }