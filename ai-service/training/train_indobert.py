"""Fine-tuning IndoBERT untuk klasifikasi jenis dokumen (19 kelas, softmax).

- Input : teks OCR clean (+anonimisasi), sama dengan produksi.
- Imbalance: class-weighted cross entropy, bobot dihitung HANYA dari data latih.
- Seleksi model: macro-F1 data validasi (early stopping). Data uji tidak disentuh.
- GPU disarankan (Google Colab). CPU bisa, tapi lambat.

Output: models/indobert/ (model + tokenizer + training_meta.json)
Jalankan:
    python -m training.train_indobert --epochs 8 --lr 3e-5 --batch 8
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from datetime import datetime

from .common import MODELS, SEED, load_labels, load_split, model_text, set_seed

BASE_MODEL = "indobenchmark/indobert-base-p1"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-model", default=BASE_MODEL)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--patience", type=int, default=2)
    ap.add_argument("--out", default=str(MODELS / "indobert"))
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    import numpy as np
    import torch
    from datasets import Dataset
    from sklearn.metrics import accuracy_score, f1_score
    from transformers import (AutoModelForSequenceClassification, AutoTokenizer, DataCollatorWithPadding,
                              EarlyStoppingCallback, Trainer, TrainingArguments)

    set_seed(args.seed)
    labels = load_labels()
    label2id = {l: i for i, l in enumerate(labels)}

    def to_ds(name):
        rows = load_split(name)
        return Dataset.from_dict({
            "text": [model_text(r["doc_id"]) for r in rows],
            "label": [label2id[r["label"]] for r in rows],
        })

    train_ds, val_ds = to_ds("train"), to_ds("val")
    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    tok = lambda b: tokenizer(b["text"], truncation=True, max_length=args.max_length)  # noqa: E731
    train_ds = train_ds.map(tok, batched=True, remove_columns=["text"])
    val_ds = val_ds.map(tok, batched=True, remove_columns=["text"])

    # Bobot kelas dari data LATIH saja
    counts = Counter(train_ds["label"])
    total = sum(counts.values())
    weights = torch.tensor(
        [total / (len(labels) * counts[i]) if counts.get(i) else 0.0 for i in range(len(labels))],
        dtype=torch.float,
    )

    model = AutoModelForSequenceClassification.from_pretrained(
        args.base_model,
        num_labels=len(labels),
        id2label={i: l for l, i in label2id.items()},
        label2id=label2id,
    )

    class WeightedTrainer(Trainer):
        def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
            y = inputs.pop("labels")
            out = model(**inputs)
            loss = torch.nn.functional.cross_entropy(out.logits, y, weight=weights.to(out.logits.device))
            return (loss, out) if return_outputs else loss

    def compute_metrics(pred):
        y_pred = np.argmax(pred.predictions, axis=-1)
        return {
            "accuracy": accuracy_score(pred.label_ids, y_pred),
            "macro_f1": f1_score(pred.label_ids, y_pred, average="macro", zero_division=0),
        }

    steps_per_epoch = math.ceil(len(train_ds) / args.batch)
    warmup_steps = max(1, round(0.1 * steps_per_epoch * args.epochs))

    training_args = TrainingArguments(
        output_dir=str(MODELS / "_checkpoints"),
        num_train_epochs=args.epochs,
        learning_rate=args.lr,
        per_device_train_batch_size=args.batch,
        per_device_eval_batch_size=args.batch,
        weight_decay=0.01,
        warmup_steps=warmup_steps,  # 10% langkah; warmup_ratio sudah deprecated di transformers 5
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=2,
        load_best_model_at_end=True,
        metric_for_best_model="macro_f1",
        greater_is_better=True,
        logging_steps=10,
        seed=args.seed,
        fp16=torch.cuda.is_available(),
        report_to=[],
    )

    trainer = WeightedTrainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        data_collator=DataCollatorWithPadding(tokenizer),
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=args.patience)],
    )
    trainer.train()
    val_metrics = trainer.evaluate()

    trainer.save_model(args.out)
    tokenizer.save_pretrained(args.out)
    version = f"indobert-r3-{datetime.now():%Y%m%d}"
    meta = {
        "model_version": version,
        "base_model": args.base_model,
        "hyperparameters": {k: getattr(args, k) for k in ("epochs", "lr", "batch", "max_length", "patience", "seed")},
        "train_size": len(train_ds),
        "val_size": len(val_ds),
        "class_weights": {labels[i]: round(float(w), 4) for i, w in enumerate(weights)},
        "val_metrics": {k: round(float(v), 4) for k, v in val_metrics.items() if isinstance(v, (int, float))},
    }
    (MODELS / "indobert" / "training_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Model tersimpan: {args.out} ({version}) val macro-F1={meta['val_metrics'].get('eval_macro_f1')}")


if __name__ == "__main__":
    main()
