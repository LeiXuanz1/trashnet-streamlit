"""Enhanced ResNet-50 (Li et al., 2025) as used in the study, without a torchvision dependency.

The layer names match torchvision's ResNet-50, so the checkpoint trained in the study
(state_dict of Model 3, Scenario 2a) loads directly.

Changes from ResNet-50:
  - conv1 is a redundancy-weighted feature fusion module (7x7, 5x5, 3x3 branches, stride 2;
    F1 = C7, F2 = C5 - C7, F3 = C3 - C5; Concat[aF1, bF2, gF3], a + b + g = 1 by softmax);
  - the 3x3 convolution of every bottleneck is a depthwise separable convolution.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

NUM_CLASSES = 6


class RedundancyWeightedFusion(nn.Module):
    def __init__(self, in_ch=3, out_ch=64):
        super().__init__()
        self.b7 = nn.Conv2d(in_ch, out_ch, 7, stride=2, padding=3, bias=False)
        self.b5 = nn.Conv2d(in_ch, out_ch, 5, stride=2, padding=2, bias=False)
        self.b3 = nn.Conv2d(in_ch, out_ch, 3, stride=2, padding=1, bias=False)
        self.logits = nn.Parameter(torch.zeros(3))

    def weights(self):
        return F.softmax(self.logits, dim=0)  # alpha, beta, gamma

    def forward(self, x):
        c7, c5, c3 = self.b7(x), self.b5(x), self.b3(x)
        a, b, g = self.weights()
        return torch.cat([a * c7, b * (c5 - c7), g * (c3 - c5)], dim=1)


def depthwise_separable(ch, stride):
    return nn.Sequential(
        nn.Conv2d(ch, ch, 3, stride=stride, padding=1, groups=ch, bias=False),
        nn.Conv2d(ch, ch, 1, bias=False),
    )


class Bottleneck(nn.Module):
    expansion = 4

    def __init__(self, in_ch, width, stride):
        super().__init__()
        out_ch = width * self.expansion
        self.conv1 = nn.Conv2d(in_ch, width, 1, bias=False)
        self.bn1 = nn.BatchNorm2d(width)
        self.conv2 = depthwise_separable(width, stride)
        self.bn2 = nn.BatchNorm2d(width)
        self.conv3 = nn.Conv2d(width, out_ch, 1, bias=False)
        self.bn3 = nn.BatchNorm2d(out_ch)
        self.relu = nn.ReLU(inplace=True)
        self.downsample = None
        if stride != 1 or in_ch != out_ch:
            self.downsample = nn.Sequential(nn.Conv2d(in_ch, out_ch, 1, stride=stride, bias=False),
                                            nn.BatchNorm2d(out_ch))

    def forward(self, x):
        idt = x if self.downsample is None else self.downsample(x)
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.relu(self.bn2(self.conv2(out)))
        out = self.bn3(self.conv3(out))
        return self.relu(out + idt)


class EnhancedResNet50(nn.Module):
    def __init__(self, num_classes=NUM_CLASSES):
        super().__init__()
        self.conv1 = RedundancyWeightedFusion(3, 64)
        self.bn1 = nn.BatchNorm2d(192)
        self.relu = nn.ReLU(inplace=True)
        self.maxpool = nn.MaxPool2d(3, stride=2, padding=1)
        in_ch = 192
        layers = []
        for width, blocks, stride in [(64, 3, 1), (128, 4, 2), (256, 6, 2), (512, 3, 2)]:
            seq = []
            for i in range(blocks):
                seq.append(Bottleneck(in_ch, width, stride if i == 0 else 1))
                in_ch = width * 4
            layers.append(nn.Sequential(*seq))
        self.layer1, self.layer2, self.layer3, self.layer4 = layers
        self.avgpool = nn.AdaptiveAvgPool2d(1)
        self.fc = nn.Linear(2048, num_classes)

    def features(self, x):
        x = self.maxpool(self.relu(self.bn1(self.conv1(x))))
        return self.layer4(self.layer3(self.layer2(self.layer1(x))))

    def forward(self, x):
        return self.fc(torch.flatten(self.avgpool(self.features(x)), 1))
