# Reproduce the financial table structure model

This offline maintainer tool converts [Microsoft Table Transformer v1.1 Fin](https://huggingface.co/microsoft/table-transformer-structure-recognition-v1.1-fin/tree/c8e8338b3aad32867e015e81a7a4fc48b4c955d1) to a single ONNX file. It predicts table structure. The local readers supply text and numbers separately. Users do not need the export tools.

## Rebuild

Use an Apple silicon Mac with Python 3.13.18. Run these commands from the repository root. The two downloads are the original configuration and Safetensors weights. The script checks both SHA-256 digests before loading them from an isolated temporary directory. It opens no network connections.

```sh
set -e
work="$(mktemp -d)"
python3.13 -m venv "$work/venv"
"$work/venv/bin/python" -m pip install --only-binary=:all: \
  torch==2.16.0 transformers==5.27.1 onnx==1.24.0 safetensors==0.8.0 \
  numpy==2.5.5 pillow==13.0.0
url="https://huggingface.co/microsoft/table-transformer-structure-recognition-v1.1-fin/resolve/c8e8338b3aad32867e015e81a7a4fc48b4c955d1"
for file in config.json model.safetensors; do
  curl -q -fsSL --proto '=https' --proto-redir '=https' "$url/$file" -o "$work/$file"
done
"$work/venv/bin/python" -IB Tests/StructureModel/export.py "$work" "$work/fin.onnx"
```

The export uses ONNX opset 17 and the TorchScript exporter. Its graph accepts one RGB image at a time with dynamic height and width. Expected outputs are 125 class distributions (logits) and 125 normalized center and size boxes. Preprocessing and box filtering happen outside the graph. The file contains its weights, with no external tensor files.

The expected output is 115,844,179 bytes with SHA-256 `23b91852e977fe1449c39649d898cb49500829ecb28e9e4e53f19f39aba96096`. A different hash stops the export. Investigate differences before making any change to a published pin. Never overwrite a published model.

## Attribution

Microsoft released [Table Transformer](https://github.com/microsoft/table-transformer) under the [MIT license](LICENSE.txt). The [model card](https://huggingface.co/microsoft/table-transformer-structure-recognition-v1.1-fin/blob/c8e8338b3aad32867e015e81a7a4fc48b4c955d1/README.md) identifies the training dataset as FinTabNet.c and the license as MIT. Preserve the Microsoft copyright and license alongside redistributed model files. LocalTable exports the model to ONNX without retraining it.
