import torch.nn as nn
from torchvision import models


def build_model(n_class=3):
    """MobileNetV2 dengan head baru. Bobot diambil dari model/model_mood.pt
    (weights=None, jadi tidak ada download dari internet)."""
    net = models.mobilenet_v2(weights=None)
    net.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(1280, n_class))
    return net
