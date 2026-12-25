"""
gradcam.py — Grad-CAM cho model ảnh-malware (DÙNG CHUNG detect / family / behavior).
Sinh heatmap phủ lên ảnh byte 3 kênh, chỉ vùng model dựa vào để quyết định.
Vừa là CLI, vừa import được (class GradCAM) cho dashboard.

CLI:
    python scripts/gradcam.py --ckpt best.pt --model-name densenet121 --num-classes 6 \
        --channel-stats channel_stats_behavior.json --image path/to/sha.png \
        --target auto --out cam.png
  --target: auto (argmax logit) | <int> chỉ số nhãn cần giải thích.
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from torchvision import transforms

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from src.models.factory import build_model     # trong repo
except Exception:
    try:
        from src_models.factory import build_model  # trong gói bàn giao (src_models/)
    except Exception:
        sys.path.insert(0, str(Path(__file__).resolve().parent / "src_models"))
        from factory import build_model             # type: ignore

import matplotlib; matplotlib.use("Agg")
import matplotlib.cm as cm


def target_layer(model, name):
    if name in ("densenet121", "vgg16", "convnext_tiny"):
        return model.features
    if name == "resnet50":
        return model.layer4
    raise ValueError(f"Chưa hỗ trợ target layer cho {name}")


class GradCAM:
    def __init__(self, model, layer):
        self.model = model.eval()
        self.acts = None; self.grads = None
        layer.register_forward_hook(self._fwd)

    def _fwd(self, m, i, o):
        self.acts = o
        o.register_hook(lambda g: setattr(self, "grads", g))

    def __call__(self, x, target=None):
        self.model.zero_grad()
        out = self.model(x)                        # (1, C)
        if target is None or target == "auto":
            target = int(out.argmax(1).item())
        out[0, int(target)].backward()
        w = self.grads.mean(dim=(2, 3), keepdim=True)          # (1,K,1,1)
        cam = torch.relu((w * self.acts).sum(1, keepdim=True))[0, 0]  # (h,w)
        cam = cam / (cam.max() + 1e-8)
        return cam.detach().cpu().numpy(), int(target)


def load_model(ckpt, name, num_classes, in_chans=3, device="cpu"):
    model = build_model(name, num_classes, False, False, in_chans)
    ck = torch.load(ckpt, map_location=device, weights_only=False)
    state = ck.get("model_state") or ck.get("model") or ck
    model.load_state_dict(state)
    return model.to(device)


def preprocess(png, channel_stats, img_size=224):
    st = json.loads(Path(channel_stats).read_text(encoding="utf-8"))
    base = Image.open(png).convert("RGB").resize((img_size, img_size))
    tfm = transforms.Compose([transforms.ToTensor(), transforms.Normalize(st["mean"], st["std"])])
    return tfm(base).unsqueeze(0), base


def make_overlay(cam, base_img, mode="red", alpha=0.6, threshold=0.4):
    w, h = base_img.size
    cam_r = np.array(Image.fromarray((cam * 255).astype("uint8")).resize((w, h), Image.BILINEAR)) / 255.0
    if mode == "jet":                                   # phủ màu jet toàn ảnh (kiểu cũ)
        heat = (cm.jet(cam_r)[..., :3] * 255).astype("uint8")
        return Image.fromarray((np.array(base_img) * (1 - alpha) + heat * alpha).astype("uint8"))
    # mode="red": nền ẢNH XÁM, chỉ TÔ ĐỎ vùng chú ý cao (cam >= threshold), phần còn lại giữ xám
    gray = np.array(base_img.convert("L").convert("RGB")).astype(float)
    a = np.clip((cam_r - threshold) / (1 - threshold + 1e-8), 0, 1)   # 0 dưới ngưỡng → ramp tới 1
    a = (a * alpha)[..., None]
    red = np.zeros_like(gray); red[..., 0] = 255
    return Image.fromarray((gray * (1 - a) + red * a).astype("uint8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--model-name", default="densenet121")
    ap.add_argument("--num-classes", type=int, required=True, help="detect=2, family=16, behavior=6")
    ap.add_argument("--in-chans", type=int, default=3)
    ap.add_argument("--channel-stats", required=True)
    ap.add_argument("--image", required=True, help="Ảnh byte 3 kênh (.png).")
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--target", default="auto")
    ap.add_argument("--out", default="gradcam.png")
    ap.add_argument("--mode", choices=["red", "jet"], default="red",
                    help="red=nền xám, chỉ tô đỏ vùng nóng (mặc định); jet=phủ màu toàn ảnh")
    ap.add_argument("--threshold", type=float, default=0.4, help="Ngưỡng cam bắt đầu tô đỏ (mode red)")
    ap.add_argument("--alpha", type=float, default=0.6)
    args = ap.parse_args()

    model = load_model(args.ckpt, args.model_name, args.num_classes, args.in_chans)
    x, base = preprocess(args.image, args.channel_stats, args.img_size)
    gc = GradCAM(model, target_layer(model, args.model_name))
    tgt = args.target if args.target == "auto" else int(args.target)
    cam, used = gc(x, tgt)
    make_overlay(cam, base, args.mode, args.alpha, args.threshold).save(args.out)
    print(f"Grad-CAM (target={used}) → {args.out}")


if __name__ == "__main__":
    main()
