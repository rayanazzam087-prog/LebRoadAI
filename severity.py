DAMAGE_WEIGHTS = {
    "Longitudinal Crack": 1.0,
    "Transverse Crack": 1.5,
    "Alligator Crack": 2.5,
    "Other Corruption": 2.0,
    "Pothole": 4.0,
}


def calculate_severity(
    detections
):
    """
    Prototype maintenance-priority score.

    It considers:
    - damage type
    - size of detected area
    - AI confidence
    - multiple detected objects

    It is NOT a formal civil-engineering
    pavement-condition standard.
    """

    if not detections:

        return {
            "label":
                "No Damage",

            "score":
                0.0,

            "road_condition_score":
                100,
        }

    total_score = 0.0

    for detection in detections:

        damage_type = (
            detection[
                "class_name"
            ]
        )

        confidence = (
            detection[
                "confidence"
            ]
        )

        area_ratio = (
            detection.get(
                "area_ratio",
                0.0,
            )
        )

        base_weight = (
            DAMAGE_WEIGHTS.get(
                damage_type,
                1.0,
            )
        )

        if area_ratio >= 0.30:

            size_factor = 4.0

        elif area_ratio >= 0.15:

            size_factor = 3.0

        elif area_ratio >= 0.05:

            size_factor = 2.0

        else:

            size_factor = 1.0

        confidence_factor = (
            0.5
            + confidence
        )

        damage_score = (
            base_weight
            * size_factor
            * confidence_factor
        )

        total_score += (
            damage_score
        )

    if total_score >= 8:

        priority = "High"

    elif total_score >= 3:

        priority = "Medium"

    else:

        priority = "Low"

    road_condition_score = max(
        0,
        round(
            100
            - min(
                total_score * 7,
                100,
            )
        )
    )

    return {
        "label":
            priority,

        "score":
            round(
                total_score,
                2,
            ),

        "road_condition_score":
            road_condition_score,
    }