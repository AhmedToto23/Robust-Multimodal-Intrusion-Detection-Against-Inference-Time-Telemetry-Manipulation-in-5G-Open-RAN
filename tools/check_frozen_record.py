"""Rebuild the frozen record of notebook 05 and compare its checksum with the stored one (issue R2).

Notebook 05 hashes its choices (best epochs, validation losses, primary seeds, weight hashes,
configuration, class weight and split) before it opens the test set. The committed notebook has no
run record for that cell. This script rebuilds the record from the committed checkpoints.
It reads files only: nothing is trained, predicted or manipulated.

    python tools/check_frozen_record.py            # exit 1 if the checksums differ
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
ARCHS = ["mlp", "cnn", "lstm", "gru", "resmlp", "ft_transformer"]
MODALITIES = ["network", "radio", "multimodal"]


def state_sha256(state) -> str:
    digest = hashlib.sha256()
    for key in sorted(state):
        digest.update(key.encode())
        digest.update(state[key].detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def rebuild(root: Path = ROOT) -> dict:
    """Same structure as `_frozen` in notebook 05, filled from the 18 checkpoint files and the split."""
    used = json.loads((root / "Results/deep_learning_comparison/configuration_used.json").read_text(encoding="utf-8"))
    config = used["CONFIG"]
    seeds = config["seeds"]
    manifest = root / "Results/split_manifest.csv"
    split = pd.read_csv(manifest)
    train = split[split.partition == "train"].is_attack
    record, stored = {}, {used["frozen_record_sha256"]}
    for arch in ARCHS:
        for modality in MODALITIES:
            path = root / "Models/deep_learning/comparison" / f"{modality}_{arch}.pt"
            checkpoint = torch.load(path, map_location="cpu", weights_only=True)
            stored.add(checkpoint["frozen_record_sha256"])
            runs = checkpoint["runs"]
            record[f"{arch}|{modality}"] = {
                "seeds": seeds,
                "primary_seed": min((runs[s]["best_val_loss"], i, s) for i, s in enumerate(seeds))[2],
                "threshold": config["threshold"],
                "best_epoch": [runs[s]["best_epoch"] for s in seeds],
                "best_val_loss": [runs[s]["best_val_loss"] for s in seeds],
                "state_sha256": {str(s): state_sha256(runs[s]["state_dict"]) for s in seeds},
            }
    record["_config"] = {"CONFIG": config, "pos_weight": int((train == 0).sum()) / int((train == 1).sum()),
                         "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest()}
    rebuilt = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    return {"rebuilt": rebuilt, "stored": sorted(stored), "match": stored == {rebuilt}}


if __name__ == "__main__":
    result = rebuild()
    print("rebuilt:", result["rebuilt"])
    print("stored: ", ", ".join(result["stored"]))
    print("MATCH" if result["match"] else "MISMATCH")
    sys.exit(int(not result["match"]))
