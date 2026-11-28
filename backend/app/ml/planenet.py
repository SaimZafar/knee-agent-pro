"""Per-plane network: identical architecture to PlaneNet in the Colab training notebook, so its checkpoints load with strict=True."""
import torch, torch.nn as nn
import torchvision
from .common import TASKS


class PlaneNet(nn.Module):
    def __init__(self, pool="max"):
        super().__init__()
        m = torchvision.models.resnet18(weights=None)          # weights come from the checkpoint, no download needed
        m.fc = nn.Identity(); self.enc, self.pool, self.drop = m, pool, nn.Dropout(0.3)
        if pool == "attn":
            self.att = nn.Sequential(nn.Linear(512, 128), nn.Tanh(), nn.Linear(128, 3))
            self.heads = nn.ModuleList([nn.Linear(512, 1) for _ in TASKS])
        else:
            self.head = nn.Linear(512, 3)

    def forward(self, x, return_att=False):
        B, K = x.shape[:2]
        f = self.enc(x.flatten(0, 1)).view(B, K, -1); att = None
        if self.pool == "max":    out = self.head(self.drop(f.max(1).values))
        elif self.pool == "mean": out = self.head(self.drop(f.mean(1)))
        else:
            att = torch.softmax(self.att(f), dim=1)
            out = torch.cat([h(self.drop((att[..., j:j + 1] * f).sum(1))) for j, h in enumerate(self.heads)], 1)
        return (out, att) if return_att else out
