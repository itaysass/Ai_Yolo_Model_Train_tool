# YOLO Model Train Tool

Offline desktop annotator for building YOLO detection datasets. You draw bounding boxes on screenshots, assign class names, and export images plus YOLO-format labels ready for training.

This repository is the version used to label the **Unixi** vision models (browser chrome, PhishGuard extension popup, and related UI). The workflow is the same for any YOLO project: change the model list and point the tool at your own `data/` folder.

## What it is for

Use this when you need to:

- Label screenshots with named rectangles (buttons, windows, icons, messages, …)
- Keep a stable class ID mapping in `class.txt` (IDs never shift when you hide a class)
- Export into a per-model YOLO dataset (`images/train`, `images/val`, matching `labels/`)
- Re-open an already exported split and correct boxes or class IDs
- Reuse repeating UI layouts so you do not redraw the same toolbar on every frame

It does **not** train the network itself. After export, train with Ultralytics YOLO (or any trainer that reads YOLO txt labels).

## This version (Unixi)

The model checkboxes in the UI are the Unixi vision models:

| Model | Typical target |
| --- | --- |
| `navigation_model` | Browser chrome: Unixi toolbar icon, extension popup, tabs, refresh, login-restriction UI |
| `apps_model` | Apps tab |
| `user_model` | User tab |
| `info_model` | Info tab |
| `devices_model` | Devices tab |
| `settings_model` | Settings pane |

Each selected model is a self-contained dataset:

```
data/
  navigation_model/
    class.txt
    images/
      train/
      val/
      predict/      # optional, unlabeled frames
    labels/
      train/
      val/
  apps_model/
    ...
```

Pick **one** model at a time. The tool loads that model's `class.txt` and writes exports into that model's folders only.

## Use it for any other YOLO model

Nothing in the drawing or export pipeline is Unixi-specific except the model name list.

1. Edit `MODEL_NAMES` at the top of `annotator.py`:

```python
MODEL_NAMES = (
    "navigation_model",
    "apps_model",
    "user_model",
    "info_model",
    "devices_model",
    "settings_model",
)
```

Replace those strings with whatever datasets you want, for example:

```python
MODEL_NAMES = (
    "my_detector",
    "another_model",
)
```

2. Create (or browse to) a data root that contains one folder per name:

```
data/
  my_detector/
    class.txt          # optional until first export
    images/train
    images/val
    labels/train
    labels/val
```

3. Run the annotator, choose that data folder, tick the model, and label as usual.

Class names, box layouts, train/val split, and YOLO txt format stay the same. You can keep Unixi's names, mix in new ones, or throw the list away and start from a single custom model.

## Requirements

- Python 3.10+ (3.11/3.12 are fine)
- [PySide6](https://pypi.org/project/PySide6/)

```bash
pip install PySide6
```

`copy_class.py` also needs Pillow (`pip install Pillow`) if you use that helper.

## Run

```bash
python annotator.py
```

That is the main app (`Offline YOLO Bounding Box Annotator`).

## Typical workflow

1. **Browse Data Folder** — root that contains one subfolder per model.
2. Tick the model you are labeling. Its `class.txt` loads (or will be created on first export).
3. **Open Screenshot Folder** — source frames (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.webp`).
4. Type a class name (e.g. `refresh_button`) or pick one from the right-hand list, then drag a box.
5. **Export to Project** (`Ctrl+S`) — copies the image and writes a YOLO label file.

Split rule: every 4th new image goes to `val`; the rest go to `train`. Check **Save this image to val** to force validation without advancing that rotation. If the image is already in the dataset, only the label is rewritten (no duplicate file, no timestamp rename).

### Re-evaluate existing labels

**Open Data Folder (re-evaluate)** loads an already-exported `images/train` or `images/val` folder together with the matching labels. Boxes show `id: name`. Right-click a box to reassign its class or delete it, then export to write the label back.

### Layouts

Named rectangle sets live in `layouts.json` next to the script. Save a toolbar once, then **Add Layout Rectangles** on the next screenshot and drag the group into place. `last` / `last_` remember the two most recent drawn sets.

### Class IDs

List position in `class.txt` **is** the YOLO class id. New names are appended. Deleting a class from the panel retires it in the UI but keeps the line in `class.txt` so later IDs do not move. Do not reorder `class.txt` by hand if you already have labels.

## Shortcuts

| Key | Action |
| --- | --- |
| `Ctrl+S` | Export |
| `Ctrl+Z` | Undo last box |
| `Ctrl+D` | Toggle draw / drag |
| `Left` / `Right` | Previous / next image |
| `Ctrl+=` / `Ctrl+-` | Zoom in / out |
| `Ctrl+0` | Reset zoom |
| `Delete` / `Backspace` | Delete selected box |

## Other files

| File | Role |
| --- | --- |
| `annotator.py` | Main annotator — start here |
| `class_manager.py` | Simpler earlier annotator (manual image/label destination paths) |
| `layouts.json` | Saved rectangle layouts for the main annotator |
| `copy_class.py` | One-off screenshot copy helper (hardcoded paths; not required for labeling) |
| `main.py` | Unused PyCharm stub |

## After labeling — train YOLO

Point Ultralytics (or your trainer) at the exported folders. Example:

```yaml
# data.yaml
path: /path/to/data/navigation_model
train: images/train
val: images/val
names:  # same order as class.txt
  0: unixi_icon
  1: extention_window
  # ...
```

```bash
yolo detect train data=data.yaml model=yolo11n.pt imgsz=1920
```

Use the image size your model was (or will be) trained with. Unixi navigation v1 used `imgsz=1920`; v2 used `2304`.
