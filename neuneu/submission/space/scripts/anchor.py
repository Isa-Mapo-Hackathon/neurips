"""Rebuild the released flat-token/word conversion on a control and derive the 90M CNN anchor."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from hf_olmo import OLMoForCausalLM
from transformers import GPTNeoXTokenizerFast

WORDS = 256000


def compare(a, b):
    assert a.shape == b.shape and np.array_equal(np.isnan(a), np.isnan(b))
    diff = np.abs(a[np.isfinite(a)].astype("float64") - b[np.isfinite(b)])
    return {
        "n": len(a),
        "n_nan": int(np.isnan(a).sum()),
        "mae": float(diff.mean()),
        "p99": float(np.quantile(diff, 0.99)),
        "max": float(diff.max()),
    }


@torch.inference_mode()
def losses(model_dir, tokens, boundaries, need, device):
    model = (
        OLMoForCausalLM.from_pretrained(
            str(model_dir), local_files_only=True, low_cpu_mem_usage=True
        )
        .eval()
        .to(device)
    )
    # ai2-olmo 0.2.2 hardcodes 1e-5. DataDecide pins its RMS normalization epsilon in config.json.
    from olmo.model import RMSLayerNorm

    config = json.loads((model_dir / "config.json").read_text())
    norms = [layer for layer in model.modules() if isinstance(layer, RMSLayerNorm)]
    assert len(norms) == 2 * config["n_layers"] + 1
    for layer in norms:
        layer.eps = config["layer_norm_eps"]
    driver_peak = 0
    parts = []
    total = 0
    for i, start in enumerate(boundaries):
        ids = np.array(
            tokens[start : min(boundaries[i + 1], start + 1024)], dtype="int64"
        )
        inputs = torch.from_numpy(ids).unsqueeze(0).to(device)
        # Bound the number of Metal graph shapes. Right padding is invisible to causal queries.
        padded = ((len(ids) + 127) // 128) * 128
        inputs = torch.nn.functional.pad(inputs, (0, padded - len(ids)), value=0)
        logits = model(
            input_ids=inputs, attention_mask=inputs.ne(0).long(), use_cache=False
        ).logits
        targets = inputs[0, 1 : len(ids)]
        ce = torch.nn.functional.cross_entropy(
            logits[0, : len(ids) - 1], targets, reduction="none"
        )
        ce = torch.where((ce == 0) & torch.signbit(ce), 1e-12, ce)
        ce = torch.where(targets != 0, ce, 0).cpu().numpy()
        # The author's right-padded labels yield zero on short documents. At the 1024 cap the trainer appends NaN.
        parts.append(np.append(ce, np.float32(np.nan if len(ids) == 1024 else 0)))
        del logits, inputs, targets, ce
        total += len(ids)
        if device == "mps":
            driver_peak = max(driver_peak, torch.mps.driver_allocated_memory())
        if i % 100 == 0:
            print(f"document {i + 1}, tokens {total}", flush=True)
        if device == "mps" and (
            i % 8 == 0
            or torch.mps.driver_allocated_memory()
            > 0.75 * torch.mps.recommended_max_memory()
        ):
            torch.mps.empty_cache()
        if total >= need:
            return np.concatenate(parts), i + 1, driver_peak
    raise ValueError("Shard ended before requested prefix")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("checkout", type=Path)
    ap.add_argument("size", choices=["90M", "150M", "530M", "750M", "1B", "300M"])
    ap.add_argument("--device", choices=["cpu", "mps"], default="cpu")
    a = ap.parse_args()
    root = a.root
    sys.path.insert(0, str(a.checkout))
    from scripts.convert_to_word_losses import (
        apply_word_mapping,
        precompute_word_mapping,
    )
    from src.meta.word_loss_converter import WordLossConverter

    cv = WordLossConverter.__new__(WordLossConverter)
    cv.tokenizer = GPTNeoXTokenizerFast.from_pretrained(
        str(root / "neox"), local_files_only=True
    )
    cv.tokenizer.clean_up_tokenization_spaces = False
    tokens = np.load(root / "shard/val_00000141_tokens.npy", mmap_mode="r")
    bounds = np.load(root / "shard/val_00000141_boundaries.npy")
    base = a.checkout / "data/DataDecide-c4-300M/step10000-seed-default"
    reference = np.load(base / "word_losses_shard_00000141.npy", mmap_mode="r")
    released_raw = np.load(root / "shard/eval_losses_shard_00000141.npy", mmap_mode="r")
    ref_bounds = json.loads((base / "word_losses_shard_00000141.json").read_text())[
        "word_boundaries"
    ]
    n = int(np.searchsorted(ref_bounds, WORDS))
    mapping, ranges, _ = precompute_word_mapping(tokens, bounds, cv, n)
    word_ref, word_bounds, _ = apply_word_mapping(released_raw, mapping, ranges)
    np.testing.assert_array_equal(word_bounds, ref_bounds[: n + 1])
    mapping_diff = compare(word_ref[:WORDS], reference[:WORDS])
    print("mapping", mapping_diff, flush=True)
    assert mapping_diff["max"] < 1e-4
    if a.size == "300M":
        n = 8
        mapping, ranges = mapping[:n], ranges[:n]
    else:
        control = json.loads((root / "control.json").read_text())
        assert control["passed"]
    raw, docs, driver_peak = losses(
        root / a.size, tokens, bounds, ranges[-1][1], a.device
    )
    word, _, _ = apply_word_mapping(raw, mapping, ranges)
    info = {
        "size": a.size,
        "device": a.device,
        "lm_documents": docs,
        "word_mapping_documents": len(ranges),
        "tokens_forwarded": len(raw),
        "sampled_metal_driver_peak_bytes": driver_peak,
        "word_mapping_control": mapping_diff,
    }
    if a.size == "300M":
        info["token_control"] = compare(raw, released_raw[: len(raw)])
        info["word_control"] = compare(word, reference[: len(word)])
        prob = lambda w: np.clip(np.exp(-np.clip(w, 0, 20)), 0, 1 - 1e-6)
        info["encoder_probability_control"] = compare(
            prob(word), prob(reference[: len(word)])
        )
        # Require average error < 0.0001 in probability and < 0.001 nats in token loss.
        info["passed"] = (
            info["encoder_probability_control"]["mae"] < 1e-4
            and info["token_control"]["mae"] < 1e-3
            and info["encoder_probability_control"]["max"] < 0.005
        )
        (root / "control.json").write_text(json.dumps(info, indent=2) + "\n")
        assert info["passed"], info
    else:
        anchor = word[:WORDS]
        assert len(anchor) == WORDS and np.isfinite(anchor).all()
        np.save(root / "anchor.npy", anchor)
        (root / "anchor.json").write_text(json.dumps(info, indent=2) + "\n")
    print(info)


if __name__ == "__main__":
    main()
