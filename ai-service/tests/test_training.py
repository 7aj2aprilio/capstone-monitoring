from app.anonymize import anonymize
from training.metrics import field_correct
from training.split import split_groups


def test_split_keeps_groups_together_and_is_reproducible():
    rows = []
    for label in ("SPH", "BAKN", "Invoice"):
        for g in range(10):
            for copy in range(2):  # 2 versi mirip per grup
                rows.append({"doc_id": f"{label}-{g}-{copy}", "label": label, "group_id": f"{label}-{g}"})
    a = split_groups(rows, (0.8, 0.1, 0.1), seed=42)
    b = split_groups(rows, (0.8, 0.1, 0.1), seed=42)
    assert a == b
    owner = {}
    for name, members in a.items():
        for m in members:
            assert owner.setdefault(m["group_id"], name) == name
    for label in ("SPH", "BAKN", "Invoice"):
        assert any(m["label"] == label for m in a["test"])


def test_rare_class_with_two_groups_gets_test_sample():
    rows = [{"doc_id": f"J{i}", "label": "JIB", "group_id": f"J{i}"} for i in range(2)]
    out = split_groups(rows, (0.8, 0.1, 0.1), seed=1)
    assert len(out["test"]) == 1 and len(out["train"]) == 1


def test_anonymize_keeps_document_number_and_date():
    text = ("Nomor : 123/HK.810/GSD-R3/XI/2026 tanggal 17 November 2026\n"
            "Hubungi 0812-3456-7890 atau budi@contoh.co.id\nNo. Rekening: 1234567890 NIK 3578012345678901")
    out = anonymize(text)
    assert "123/HK.810/GSD-R3/XI/2026" in out and "17 November 2026" in out
    assert "[TELEPON]" in out and "[EMAIL]" in out and "[REKENING]" in out and "[NIK]" in out
    assert "0812" not in out and "budi@" not in out


def test_field_correct_rules():
    assert field_correct("perihal", "", {"value": None, "status": "not_available"})
    assert not field_correct("perihal", "", {"value": "x", "status": "ok"})
    assert field_correct("nomor_dokumen", "12 / AB / 2026", {"value": "12/AB/2026", "status": "ok"})
    assert field_correct("perihal", "Penawaran  Harga", {"value": "penawaran harga", "status": "ok"})
