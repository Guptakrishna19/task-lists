# ML & Deep Learning Best Practices

Always split datasets into train, validation, and held-out test sets and set fixed random seeds (such as `42`) for reproducible runs.

Fit preprocessing scalers like `StandardScaler` only on the training set, then reuse them to transform validation and test data to prevent data leakage.

During PyTorch training, clear old gradients with `optimizer.zero_grad()` at the start of every batch, return raw logits for `CrossEntropyLoss` (never append `Softmax`), and check `requires_grad` so weights are not accidentally frozen.

Switch to `model.eval()` and wrap validation/test loops inside `torch.no_grad()` to disable dropout and skip unnecessary gradient tracking.
