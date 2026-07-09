import os
from pathlib import Path
from datetime import datetime
from PIL import Image


# ====== DESTINATION PATHS ======
DEST_PENDING = Path(r"C:\Users\itay.s\PycharmProjects\py_vision_automation\assets\stages\pending_state")
DEST_PATIENT = Path(r"C:\Users\itay.s\PycharmProjects\py_vision_automation\assets\stages\PatientList")

# Create folders if not exist
DEST_PENDING.mkdir(parents=True, exist_ok=True)
DEST_PATIENT.mkdir(parents=True, exist_ok=True)


def timestamp_name():
    """
    Returns timestamp like: 20251225074104358.png
    """
    now = datetime.now()
    return now.strftime("%Y%m%d%H%M%S%f")[:-3] + ".png"  # remove last 3 digits for milliseconds


def convert_and_copy(src_path: Path, dest_folder: Path):
    """
    Convert JPG to PNG and save with timestamp name
    """
    try:
        new_name = timestamp_name()
        dest_path = dest_folder / new_name

        with Image.open(src_path) as img:
            img.convert("RGB").save(dest_path, "PNG")

        print(f"Copied: {src_path} -> {dest_path}")

    except Exception as e:
        print(f"Failed for {src_path}: {e}")


def process_folder(root_path):
    root = Path(root_path)

    if not root.exists():
        print("Root path does not exist")
        return

    for file_path in root.rglob("*"):
        if not file_path.is_file():
            continue

        name = file_path.name.lower()

        if name == "pending_stage.jpg":
            convert_and_copy(file_path, DEST_PENDING)

        elif name == "patient_list.jpg":
            convert_and_copy(file_path, DEST_PATIENT)


# ====== ENTRY POINT ======
if __name__ == "__main__":
    root_folder = r"S:\screenshots\screenshot_FFRAngio-Application_netowrk_train\2026.2.17.02"   # <<< change this
    process_folder(root_folder)
