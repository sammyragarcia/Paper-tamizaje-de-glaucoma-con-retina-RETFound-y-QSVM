"""Preprocessing and frozen-encoder embeddings (RETFound and DINOv2).

Preprocessing: crop the black border around the retina, pad to square, resize to
224x224, ImageNet normalization (as in the RETFound repository).
"""

from pathlib import Path

import numpy as np
from PIL import Image

IMAGE_SIZE = 224
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
RETFOUND_REPO = "YukunZhou/RETFound_mae_natureCFP"
DINOV2_TIMM = "vit_large_patch14_dinov2.lvd142m"


def crop_to_retina(image, threshold=15):
    """Crop to the bounding box of non-black pixels and pad to a square."""
    rgb = np.asarray(image.convert("RGB"))
    ys, xs = np.nonzero(rgb.max(axis=2) > threshold)
    if len(ys):
        rgb = rgb[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    h, w = rgb.shape[:2]
    side = max(h, w)
    canvas = np.zeros((side, side, 3), dtype=np.uint8)
    canvas[(side - h) // 2 : (side - h) // 2 + h, (side - w) // 2 : (side - w) // 2 + w] = rgb
    return Image.fromarray(canvas)


def preprocess(image):
    """PIL image -> float32 array (3, 224, 224), normalized."""
    square = crop_to_retina(image).resize((IMAGE_SIZE, IMAGE_SIZE), Image.BICUBIC)
    array = (np.asarray(square, dtype=np.float32) / 255.0 - MEAN) / STD
    return array.transpose(2, 0, 1)


def load_retfound(token=None):
    import timm
    import torch
    from huggingface_hub import snapshot_download

    folder = Path(snapshot_download(RETFOUND_REPO, token=token))
    weights = sorted(folder.glob("*.pth")) + sorted(folder.glob("*.bin"))
    if not weights:
        raise FileNotFoundError(f"No .pth/.bin weights in {folder}: {list(folder.iterdir())}")
    checkpoint = torch.load(weights[0], map_location="cpu", weights_only=False)
    state = checkpoint.get("model", checkpoint)
    state = {
        k: v for k, v in state.items() if not k.startswith(("decoder", "mask_token", "head"))
    }
    if "norm.weight" not in state and "fc_norm.weight" in state:
        state["norm.weight"] = state.pop("fc_norm.weight")
        state["norm.bias"] = state.pop("fc_norm.bias")
    # Mean of the final-normalized patch tokens (class token excluded).
    model = timm.create_model(
        "vit_large_patch16_224", pretrained=False, num_classes=0, global_pool="avg", fc_norm=False
    )
    missing, unexpected = model.load_state_dict(state, strict=False)
    if missing:
        raise RuntimeError(f"RETFound weights did not load: missing {missing}")
    if unexpected:
        print("RETFound: ignored keys", unexpected)
    return model.eval()


def load_dinov2():
    import timm

    # Class token of ViT-L/14, positional embedding resized to 224x224 input.
    return timm.create_model(DINOV2_TIMM, pretrained=True, num_classes=0, img_size=IMAGE_SIZE).eval()


def extract(model, paths, batch_size=32, num_workers=2):
    import os

    import torch
    from torch.utils.data import DataLoader, Dataset

    class Images(Dataset):
        def __len__(self):
            return len(paths)

        def __getitem__(self, i):
            with Image.open(paths[i]) as image:
                return torch.from_numpy(preprocess(image))

    device = "cuda" if torch.cuda.is_available() else "cpu"
    # Half precision only where the GPU runs it fast (Volta or newer, e.g. Kaggle T4/P100
    # excluded); older cards such as a GTX 1060 run fp16 far slower than fp32.
    use_amp = device == "cuda" and torch.cuda.get_device_capability() >= (7, 0)
    # Windows spawns workers and cannot pickle the local Dataset class.
    if os.name == "nt":
        num_workers = 0
    model = model.to(device)
    loader = DataLoader(Images(), batch_size=batch_size, num_workers=num_workers)
    chunks = []
    with torch.no_grad(), torch.autocast(device, enabled=use_amp):
        for i, batch in enumerate(loader):
            chunks.append(model(batch.to(device)).float().cpu().numpy())
            if i % 20 == 0:
                print(f"  {i * batch_size}/{len(paths)}")
    features = np.concatenate(chunks)
    if not np.isfinite(features).all():
        raise ValueError("Non-finite values in embeddings")
    return features
