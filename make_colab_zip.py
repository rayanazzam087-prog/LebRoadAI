from pathlib import Path
import zipfile

PROJECT_ROOT = Path(__file__).resolve().parent

SPLIT_DIR = PROJECT_ROOT / "dataset" / "lebroad_split"
YAML_FILE = PROJECT_ROOT / "dataset" / "rdd2022.yaml"

OUTPUT_ZIP = PROJECT_ROOT / "lebroad_dataset.zip"

print("Creating Colab dataset ZIP...")

with zipfile.ZipFile(
    OUTPUT_ZIP,
    "w",
    compression=zipfile.ZIP_DEFLATED
) as zipf:

    # Add train + validation folders
    for file_path in SPLIT_DIR.rglob("*"):

        if file_path.is_file():

            relative_path = file_path.relative_to(
                SPLIT_DIR.parent
            )

            zipf.write(
                file_path,
                relative_path
            )

    # Add YAML file
    zipf.write(
        YAML_FILE,
        YAML_FILE.name
    )

print("\nFinished.")
print("ZIP created at:")
print(OUTPUT_ZIP)
print(
    f"Size: {OUTPUT_ZIP.stat().st_size / (1024**3):.2f} GB"
)