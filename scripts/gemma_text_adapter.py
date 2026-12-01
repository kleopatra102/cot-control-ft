#!/usr/bin/env python3
"""Gemma 4 LoRA adapter -> text-only adapter for the lookup RL (ilinca-stego-rl loads Gemma 4 as a text-only model).

Renames the weight keys `model.language_model.` -> `model.`, drops any vision/audio tower weights, and copies the config with
the same target modules. Writes <adapter>-text next to the input by default (e.g. ckpts/Bp/step-final -> step-final-text).

    python scripts/gemma_text_adapter.py results/gemma12/ckpts/Bpv2d/step-final
"""
import json, shutil, sys
from pathlib import Path
from safetensors.torch import load_file, save_file

src = Path(sys.argv[1]); out = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_name(src.name + "-text")
out.mkdir(parents=True, exist_ok=True)
w = load_file(src / "adapter_model.safetensors"); new = {}
for k, v in w.items():
    if "language_model." not in k: continue          # vision / audio towers are not part of the text model
    new[k.replace("model.language_model.", "model.")] = v
save_file(new, out / "adapter_model.safetensors", metadata={"format": "pt"})
for f in src.iterdir():
    if f.name != "adapter_model.safetensors" and f.is_file(): shutil.copy(f, out / f.name)
print(f"{len(w)} tensors -> {len(new)} text-only tensors -> {out}")
