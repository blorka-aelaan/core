from pathlib import Path

import kullan


def _kullan(dosyalar):
    kullanici = object.__new__(kullan.Kullan)
    kullanici._dosyalar = [str(path) for path in dosyalar]
    return kullanici


def test_nested_file_search_target_is_judged_by_its_actual_path(
    tmp_path, monkeypatch
):
    root = tmp_path / "safe"
    nested = root / "subdir"
    nested.mkdir(parents=True)
    name = "target file.txt"
    actual = nested / name
    duplicate = root / name
    actual.write_text("nested", encoding="utf-8")
    duplicate.write_text("different file", encoding="utf-8")

    monkeypatch.setattr(kullan, "GUVENLI_KOKLER", (str(root),))
    kullanici = _kullan([actual])
    target = kullanici._h_dosya_bul()
    assert target is not None
    assert target["kok"] == str(root)
    assert target["_yargic_yolu"] == str(actual)

    kullanici.hedef = target
    assert kullanici._dogrula(
        str(actual) + "\n",
        ["find", str(root), "-name", name],
    )
    assert not kullanici._dogrula(
        str(duplicate) + "\n",
        ["find", str(root), "-name", name],
    )
    assert not kullanici._dogrula(
        name + "\n",
        ["ls", str(root)],
    )


def test_direct_file_targets_without_judge_path_remain_compatible(tmp_path):
    root = tmp_path / "safe"
    root.mkdir()
    target_file = root / "visible.txt"
    target_file.write_text("visible", encoding="utf-8")

    kullanici = _kullan([])
    kullanici.hedef = {
        "tip": "DOSYA_BUL",
        "ad": target_file.name,
        "kok": str(root),
    }

    assert kullanici._dogrula(
        target_file.name + "\n",
        ["ls", str(root)],
    )


def test_file_search_judge_path_cannot_escape_search_root(tmp_path):
    root = tmp_path / "safe"
    outside = tmp_path / "outside.txt"
    root.mkdir()
    outside.write_text("outside", encoding="utf-8")

    kullanici = _kullan([])
    kullanici.hedef = {
        "tip": "DOSYA_BUL",
        "ad": outside.name,
        "kok": str(root),
        "_yargic_yolu": str(outside),
    }

    assert not kullanici._dogrula(
        str(outside) + "\n",
        ["find", str(root), "-name", outside.name],
    )
