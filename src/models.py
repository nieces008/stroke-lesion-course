from __future__ import annotations
import torch
import torch.nn as nn
import torch.nn.functional as F

# All models receive a 3 x 128 x 128 tensor (FLAIR, DWI, ADC) and return 1 x 128 x 128 logits.


class MLP(nn.Module):
    """A plain fully-connected segmentation baseline: image -> mask, without spatial weight sharing."""
    def __init__(self, in_ch=3, size=128, hidden=512):
        super().__init__()
        self.size = size
        self.net = nn.Sequential(
            nn.Flatten(),
            nn.Linear(in_ch * size * size, hidden),
            nn.BatchNorm1d(hidden),
            nn.ReLU(inplace=True),
            nn.Dropout(0.30),
            nn.Linear(hidden, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.30),
            nn.Linear(256, size * size),
        )

    def forward(self, x):
        return self.net(x).view(x.size(0), 1, self.size, self.size)


class CNN(nn.Module):
    """Encoder-only CNN baseline. It produces a coarse 16x16 mask and upsamples it, without skip connections."""
    def __init__(self, in_ch=3):
        super().__init__()
        self.encoder = nn.Sequential(
            self._block(in_ch, 32),
            nn.MaxPool2d(2),      # 64
            self._block(32, 64),
            nn.MaxPool2d(2),      # 32
            self._block(64, 128),
            nn.MaxPool2d(2),      # 16
            self._block(128, 256),
        )
        self.head = nn.Conv2d(256, 1, kernel_size=1)

    @staticmethod
    def _block(cin, cout):
        return nn.Sequential(
            nn.Conv2d(cin, cout, 3, padding=1, bias=False),
            nn.BatchNorm2d(cout),
            nn.ReLU(inplace=True),
            nn.Conv2d(cout, cout, 3, padding=1, bias=False),
            nn.BatchNorm2d(cout),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        h = self.encoder(x)
        logit = self.head(h)
        return F.interpolate(logit, size=x.shape[-2:], mode="bilinear", align_corners=False)


class DoubleConv(nn.Module):
    def __init__(self, cin, cout):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(cin, cout, 3, padding=1, bias=False),
            nn.BatchNorm2d(cout),
            nn.ReLU(inplace=True),
            nn.Conv2d(cout, cout, 3, padding=1, bias=False),
            nn.BatchNorm2d(cout),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.block(x)


class Down(nn.Module):
    def __init__(self, cin, cout):
        super().__init__()
        self.net = nn.Sequential(nn.MaxPool2d(2), DoubleConv(cin, cout))

    def forward(self, x):
        return self.net(x)


class Up(nn.Module):
    def __init__(self, cin, skip_ch, cout):
        super().__init__()
        self.conv = DoubleConv(cin + skip_ch, cout)

    def forward(self, x, skip):
        x = F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False)
        return self.conv(torch.cat([x, skip], dim=1))


class UNet(nn.Module):
    """U-Net with 4 down/up stages and full-resolution skip connections."""
    def __init__(self, in_ch=3, base=32):
        super().__init__()
        self.inc = DoubleConv(in_ch, base)
        self.down1 = Down(base, base * 2)
        self.down2 = Down(base * 2, base * 4)
        self.down3 = Down(base * 4, base * 8)
        self.down4 = Down(base * 8, base * 16)
        self.up1 = Up(base * 16, base * 8, base * 8)
        self.up2 = Up(base * 8, base * 4, base * 4)
        self.up3 = Up(base * 4, base * 2, base * 2)
        self.up4 = Up(base * 2, base, base)
        self.outc = nn.Conv2d(base, 1, kernel_size=1)

    def forward(self, x):
        x1 = self.inc(x)
        x2 = self.down1(x1)
        x3 = self.down2(x2)
        x4 = self.down3(x3)
        x5 = self.down4(x4)
        x = self.up1(x5, x4)
        x = self.up2(x, x3)
        x = self.up3(x, x2)
        x = self.up4(x, x1)
        return self.outc(x)


def build_model(name: str):
    name = name.lower()
    if name == "mlp":
        return MLP()
    if name == "cnn":
        return CNN()
    if name == "unet":
        return UNet()
    raise ValueError(name)


def count_parameters(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
