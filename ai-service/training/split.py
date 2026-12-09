"""Split train/validation/test di tingkat GRUP dokumen, terstratifikasi per label.

Semua dokumen dengan group_id sama (salinan/versi mirip) berada di subset yang sama
(cegah kebocoran). Seed dan anggota tiap subset dicatat.

Output : data/splits/{train,val,test}.csv, data/splits/split_meta.json
Jalankan: python -m training.split [--ratios 0.8 0.1 0.1] [--seed 42]
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict

from .common import MANIFEST, MANIFEST_COLUMNS, SEED, SPLIT_DIR, read_csv, write_csv


def split_groups(rows: list[dict], ratios: tuple[float, float, float], seed: int) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[r["group_id"]].append(r)

    # Label grup = label mayoritas anggotanya
    by_label: dict[str, list[str]] = defaultdict(list)
    for gid, members in groups.items():
        label = Counter(m["label"] for m in members).most_common(1)[0][0]
        by_label[label].append(gid)

    rng = random.Random(seed)
    out = {"train": [], "val": [], "test": []}
    for label in sorted(by_label):
        gids = sorted(by_label[label])
        rng.shuffle(gids)
        n = len(gids)
        if n >= 3:
            n_test = max(1, round(n * ratios[2]))
            n_val = max(1, round(n * ratios[1]))
        elif n == 2:
            n_test, n_val = 1, 0  # kelas langka: minimal 1 di test
        else:
            n_test, n_val = 0, 0  # hanya 1 grup: masuk train (dicatat di meta)
        assign = ["test"] * n_test + ["val"] * n_val + ["train"] * (n - n_test - n_val)
        for gid, subset in zip(gids, assign):
            out[subset].extend(groups[gid])
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ratios", nargs=3, type=float, default=[0.8, 0.1, 0.1])
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    rows = read_csv(MANIFEST)
    if not rows:
        raise SystemExit("manifest.csv kosong. Jalankan prepare_data & run_ocr dulu.")

    subsets = split_groups(rows, tuple(args.ratios), args.seed)

    # Verifikasi: tidak ada grup yang muncul di dua subset
    seen = {}
    for name, members in subsets.items():
        for m in members:
            assert seen.setdefault(m["group_id"], name) == name, f"Kebocoran grup {m['group_id']}"

    for name, members in subsets.items():
        write_csv(SPLIT_DIR / f"{name}.csv", sorted(members, key=lambda r: r["doc_id"]), MANIFEST_COLUMNS)

    meta = {
        "seed": args.seed,
        "ratios": args.ratios,
        "counts": {k: len(v) for k, v in subsets.items()},
        "per_label": {
            k: dict(sorted(Counter(m["label"] for m in v).items())) for k, v in subsets.items()
        },
        "labels_without_test": sorted(
            set(r["label"] for r in rows) - set(m["label"] for m in subsets["test"])
        ),
    }
    (SPLIT_DIR / "split_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(meta["counts"]))
    if meta["labels_without_test"]:
        print("PERINGATAN: label tanpa data uji:", meta["labels_without_test"])


if __name__ == "__main__":
    main()
