# Why My Model Wasn't Training — 5 Causes & Fixes

Reproducible diagnosis guide for PyTorch models that refuse to converge (Day 35 deliverable, verified in `task.ipynb` on `sklearn.datasets.load_digits` across 10 classes with `seed=42` and 25 epochs).

## Benchmark Summary (`task.ipynb`)

| Experiment | Final Train Loss | Val Accuracy | Diagnosis |
|---|---:|---:|---|
| 1. Learning rate too low (`lr=1e-6`) | `2.3022` | `14.0%` | Stuck at random-guess loss (`ln(10) ≈ 2.30`) |
| 2. Unnormalized inputs (`×1000` scale) | `2.3032` | `10.0%` | Giant/uneven activations saturate ReLU/gradients |
| 3. `Softmax` + `CrossEntropyLoss` | `2.1992` | `26.0%` | Double-softmax shrinks gradients |
| 4. Forgot `optimizer.zero_grad()` | `3.9018` | `10.0%` | Old batch gradients accumulate and destabilize steps |
| 5. Frozen weights (`requires_grad=False`) | `2.3023` | `14.0%` | Zero trainable weights; nothing updates |
| **FIXED Baseline (`StandardScaler`, `lr=0.05`, raw logits + `CrossEntropyLoss`, `zero_grad()`)** | **`0.0864`** | **`96.0%`** | Clean convergence |

*(Loss comparison plot saved in `training_diagnosis.png`.)*

---

## 1. Learning Rate Too Low or Too High
- **Symptom:**
  - *Too low (`1e-6`):* Loss stays completely flat near `ln(num_classes)` (`2.3022`, `14.0%` val acc).
  - *Too high (`5.0` in `exercise.ipynb`):* Loss oscillates wildly or diverges to `NaN` (`33.3%` val acc on 3 classes).
- **Why it happens:** Optimizer step sizes are either too tiny to move weights meaningfully or so huge they overshoot the minimum every step.
- **Broken:**
  ```python
  optimizer = torch.optim.SGD(model.parameters(), lr=1e-6)  # barely moves
  ```
- **Fix:** Start with standard defaults (`1e-3` for `Adam`/`AdamW`, `0.01`–`0.05` for `SGD`) and run a quick learning-rate sweep or scheduler (`CosineAnnealingLR`, `ReduceLROnPlateau`).

---

## 2. Unnormalized / Mixed-Scale Input Features
- **Symptom:** Loss stays flat (`2.3032`, `10.0%` val acc) or blows up on the first few batches.
- **Why it happens:** When raw pixel values (`0–255`) or large features (`1000×`) enter linear/conv layers, activations become huge or kill ReLUs (`0` gradient), and gradients vary wildly across features.
- **Broken:**
  ```python
  # Feeding raw unscaled arrays directly into the model
  X_train_tensor = torch.tensor(X_train_raw, dtype=torch.float32)
  ```
- **Fix:** Fit normalization **only on training data** and apply the same transform to validation/test sets:
  ```python
  scaler = StandardScaler()
  X_train = scaler.fit_transform(X_train_raw)
  X_val = scaler.transform(X_val_raw)
  ```
  *(For images, use `transforms.ToTensor()` + `transforms.Normalize(mean, std)`.)*

---

## 3. Wrong Loss Function or Double-Softmax
- **Symptom:** Training runs without crashing, but loss drops very slowly and accuracy stalls (`2.1992` loss, `26.0%` val acc).
- **Why it happens:** `nn.CrossEntropyLoss()` **already applies `LogSoftmax` internally**. Adding `nn.Softmax(dim=1)` as the final model layer applies softmax twice, squashing gradients. (Using `MSELoss` on integer class labels causes a similar mismatch.)
- **Broken:**
  ```python
  model = nn.Sequential(..., nn.Linear(32, 10), nn.Softmax(dim=1))
  criterion = nn.CrossEntropyLoss()
  ```
- **Fix:** Return **raw logits** from `model.forward()` and pass them directly to `nn.CrossEntropyLoss()` with `torch.long` 1D class targets (`0..C-1`). Apply `torch.softmax(logits, dim=1)` only at inference time.

---

## 4. Forgetting `optimizer.zero_grad()`
- **Symptom:** Loss spikes or climbs higher over epochs (`3.9018` loss, `10.0%` val acc).
- **Why it happens:** PyTorch accumulates `.grad` buffers by default across `.backward()` calls. Without `optimizer.zero_grad()`, gradients from all previous batches pile up and push weights in erratic directions.
- **Broken:**
  ```python
  for xb, yb in loader:
      loss = criterion(model(xb), yb)
      loss.backward()
      optimizer.step()  # old gradients were never cleared!
  ```
- **Fix:** Clear gradients at the start of every batch step:
  ```python
  for xb, yb in loader:
      optimizer.zero_grad()
      loss = criterion(model(xb), yb)
      loss.backward()
      optimizer.step()
  ```

---

## 5. Frozen Weights (`requires_grad=False`) or Wrong Mode
- **Symptom:** Zero errors raised, yet loss stays identical epoch after epoch (`2.3023` loss, `14.0%` val acc).
- **Why it happens:** If parameters were frozen (e.g., forgetting to unfreeze or replace the classifier head during transfer learning), no gradients flow and `optimizer.step()` updates nothing. Similarly, leaving `model.eval()` active during training freezes BatchNorm stats and disables Dropout.
- **Broken:**
  ```python
  for p in model.parameters():
      p.requires_grad = False  # nothing left to train
  ```
- **Fix:** Verify trainable parameters exist before training, and always toggle `model.train()` for training and `model.eval()` + `torch.no_grad()` for validation/test:
  ```python
  trainable = [p for p in model.parameters() if p.requires_grad]
  assert len(trainable) > 0, "No trainable parameters!"
  ```

---

## Quick Pre-Flight Checklist Before Every Training Run
1. **Single-batch sanity check:** Can the model overfit 1 small batch (`16`–`32` samples) to ~`0` loss? If not, check loss function, `zero_grad()`, and `requires_grad`.
2. **Input & target check:** Assert no `NaN`/`Inf`, proper normalization, and `torch.long` targets for `CrossEntropyLoss`.
3. **Shape check:** Confirm `(N, C, H, W)` for CNNs and matching `in_features` after `Flatten()`.
