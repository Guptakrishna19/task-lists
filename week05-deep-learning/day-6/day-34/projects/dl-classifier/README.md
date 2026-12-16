# CIFAR-10 Deep Learning Image Classifier

End-to-end PyTorch image classification pipeline trained and evaluated on **CIFAR-10** (Day 34 Mini-Project).

## Project Structure
- `model.py` — `CIFAR10CNN`: 3-block Convolutional Neural Network (`Conv2d` + `BatchNorm2d` + `ReLU` + `MaxPool2d` + `Dropout2d`) with `AdaptiveAvgPool2d` and a linear classifier head.
- `train.py` — Reproducible training, validation, checkpointing (`best_model.pth`), test evaluation, and plot generation (`training_curves.png`, `confusion_matrix.png`, `metrics.json`).
- `predict.py` — Single-image inference helper with input validation and edge-case handling (missing/corrupt files, grayscale/RGBA auto-conversion to RGB, invalid tensor shapes, NaN/Inf checks).

## How to Run
From the repository root (using `.venv`):
```powershell
.\.venv\Scripts\python.exe week05-deep-learning\day-6\day-34\projects\dl-classifier\train.py --epochs 8
```

## Results (8 Epochs, CPU, Seed = 42)
- **Dataset Split:** 45,000 Train / 5,000 Validation / 10,000 Test
- **Best Validation Accuracy:** `75.04%` (Epoch 8, Val Loss: `0.6921`)
- **Test Accuracy:** `75.42%` (Test Loss: `0.6906`)

### Per-Class Test F1 Scores
| Class | F1 Score |
|---|---|
| `automobile` | 0.900 |
| `ship` | 0.870 |
| `truck` | 0.864 |
| `horse` | 0.792 |
| `frog` | 0.775 |
| `airplane` | 0.770 |
| `deer` | 0.703 |
| `dog` | 0.665 |
| `bird` | 0.636 |
| `cat` | 0.551 |

## Curves & Confusion Matrix
- Training & Validation Curves: `training_curves.png`
- Test Confusion Matrix: `confusion_matrix.png`

## Reflection
- **What worked:** `BatchNorm2d`, `Dropout2d`, and training-only data augmentation (`RandomCrop(32, padding=4)` + `RandomHorizontalFlip`) kept train and validation curves aligned (`71.49%` train vs `75.04%` val) with no overfitting.
- **What didn't / challenges:** Distinguishing visually similar animal classes (`cat` vs `dog`, `bird`) remains the hardest part at `32x32` resolution in 8 epochs.
- **Next steps:** Train for 25–30 epochs or fine-tune a pretrained ResNet on GPU, and experiment with Mixup/Cutout augmentation.
