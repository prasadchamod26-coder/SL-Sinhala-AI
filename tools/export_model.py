"""Write a training checkpoint as the small file the Android app reads.

python tools/export_model.py checkpoint.pt sinhala-model.slm

Little-endian: "SLM1", int32 layers, heads, width, block, step, vocabulary size,
each token as uint16 length + UTF-8, then every weight as float16.
"""
import struct
import sys

import torch


def weight_names(layers):
    names = ["tokens.weight", "positions.weight"]
    for i in range(layers):
        for part in ("norm1", "attention", "project", "norm2", "mlp.0", "mlp.2"):
            names += [f"blocks.{i}.{part}.weight", f"blocks.{i}.{part}.bias"]
    return names + ["norm.weight", "norm.bias"]


def export(checkpoint, output):
    saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
    config, vocabulary, weights = saved["config"], saved["vocabulary"], saved["model"]
    with open(output, "wb") as stream:
        stream.write(b"SLM1" + struct.pack("<6i", config["layers"], config["heads"], config["width"],
                                           config["block"], saved["step"], len(vocabulary)))
        for token in vocabulary:
            data = token.encode("utf-8")
            stream.write(struct.pack("<H", len(data)) + data)
        for name in weight_names(config["layers"]):
            stream.write(weights[name].to(torch.float16).contiguous().numpy().astype("<f2").tobytes())


if __name__ == "__main__":
    export(sys.argv[1], sys.argv[2])
