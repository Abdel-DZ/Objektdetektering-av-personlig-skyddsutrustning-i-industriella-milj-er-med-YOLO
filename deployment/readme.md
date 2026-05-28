# Deployment Package

Detta är den färdiga deployment-mappen för YOLO-modellen. Alla exporterade format ligger samlade här för enkel användning i olika system.

## Innehåll

- best.pt – original PyTorch-modell.
- best.onnx – ONNX-export för integration i andra ramverk.
- best.torchscript – TorchScript-version för PyTorch‑baserade applikationer.

## Syfte

Mappen används för distribution, testning och integration av modellen i externa applikationer utan att behöva hela träningsmiljön.

## Struktur

deployment/
best.pt
best.onnx
best.torchscript
README.md

## Användning

Ladda valfri modellfil i ditt mål‑system beroende på vilket format som stöds.
