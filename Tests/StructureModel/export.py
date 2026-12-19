"""Reproduce LocalTable's offline structure detector on a maintainer's Mac."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                  HF_HUB_DISABLE_TELEMETRY="1", ORT_DISABLE_TELEMETRY="1")

INPUTS = {
    "config.json": "17a8a6edfb9e394263fa6ba9b82176ebccdfcc5d6cd29121ec91572c7d6be22c",
    "model.safetensors": "b9e576cd167f6f460aebb53afc0f799e876751b5c1073b593f929aea5c13e46b",
}
OUTPUT = "23b91852e977fe1449c39649d898cb49500829ecb28e9e4e53f19f39aba96096"


def export(source, output):
    import onnx
    import torch
    from transformers import TableTransformerForObjectDetection

    class Predict(torch.nn.Module):
        def __init__(self, model):
            super().__init__()
            self.model = model

        def forward(self, x):
            y = self.model(pixel_values=x)
            return y.logits, y.pred_boxes

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    network, info = TableTransformerForObjectDetection.from_pretrained(
        str(source.resolve()), local_files_only=True, use_safetensors=True,
        output_loading_info=True,
    )
    if any(info.values()):
        raise ValueError("Model loading was incomplete.")
    model = Predict(network.eval()).eval()
    with torch.no_grad():
        torch.onnx.export(
            model, (torch.zeros(1, 3, 288, 1000),), str(output),
            input_names=["pixel_values"], output_names=["logits", "boxes"],
            dynamic_axes={"pixel_values": {2: "height", 3: "width"}},
            opset_version=17, dynamo=False, external_data=False,
        )
    graph = onnx.load(output, load_external_data=False)
    if any(t.external_data or t.data_location == onnx.TensorProto.EXTERNAL
           for t in graph.graph.initializer):
        raise ValueError("Unexpected external model data.")
    onnx.checker.check_model(graph)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Folder with the two original pinned files")
    parser.add_argument("output", type=Path, help="New ONNX file")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        for name, expected in INPUTS.items():
            data = (args.source / name).read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise SystemExit(f"Unexpected source digest for {name}")
            (root / name).write_bytes(data)
        model = root / "fin.onnx"
        export(root, model)
        data = model.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != OUTPUT:
            raise SystemExit(f"Unexpected ONNX digest {digest}. Check the build environment.")
        with args.output.open("xb") as out:
            out.write(data)
        print(f"Verified {digest}  {args.output}")


if __name__ == "__main__":
    main()
