import torch.nn as nn

class EmotionCNN(nn.Module):
    """Harus identik dengan kelas yang dipakai saat training di Colab."""
    def __init__(self, n_class=3):
        super().__init__()
        def block(i, o):
            return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o),
                                 nn.ReLU(), nn.MaxPool2d(2))
        self.features = nn.Sequential(block(1, 32), block(32, 64), block(64, 128))
        self.classifier = nn.Sequential(
            nn.Flatten(), nn.Linear(128 * 6 * 6, 128), nn.ReLU(),
            nn.Dropout(0.5), nn.Linear(128, n_class))

    def forward(self, x):
        return self.classifier(self.features(x))
