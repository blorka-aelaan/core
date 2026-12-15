from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_DATASET_DIR = Path(__file__).resolve().parent / "aelaan_x64_expanded_dataset"


class X64DatasetAdapter:
    def __init__(self, dataset_dir: str | Path = DEFAULT_DATASET_DIR) -> None:
        self.dataset_dir = Path(dataset_dir)
        self.states: list[dict[str, Any]] = []
        self.grammar: list[dict[str, Any]] = []
        self.flows: list[dict[str, Any]] = []

        self._invalid_forms: dict[tuple[str, str], str | None] = {}
        self._valid_op_forms: dict[str, list[dict[str, Any]]] = {}
        self._flag_ops: set[str] = set()
        self._op_states: dict[str, list[dict[str, Any]]] = {}

        self.reload()

    def _load_jsonl(self, filename: str) -> list[dict[str, Any]]:
        path = self.dataset_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Veri dosyası bulunamadı: {path}")

        items: list[dict[str, Any]] = []
        for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no} geçersiz JSON: {exc}") from exc
        return items

    def reload(self) -> None:
        self.states = self._load_jsonl("01_x64_emu_state_transitions.jsonl")
        self.grammar = self._load_jsonl("02_x64_grammar_rules.jsonl")
        self.flows = self._load_jsonl("03_x64_flows_symbolic.jsonl")

        self._invalid_forms.clear()
        self._valid_op_forms.clear()
        self._flag_ops.clear()
        self._op_states.clear()

        for rule in self.grammar:
            op = str(rule.get("op", "")).upper()
            if not op:
                continue
            if rule.get("valid") == 0 and "form" in rule:
                self._invalid_forms[(op, str(rule["form"]))] = rule.get("fix")
            elif rule.get("valid") == 1:
                self._valid_op_forms.setdefault(op, []).append(rule)

        for state in self.states:
            op = str(state.get("op", "")).upper()
            if not op:
                continue
            self._op_states.setdefault(op, []).append(state)
            inp = state.get("in") or {}
            out = state.get("out") or {}
            if any(inp.get(flag) != out.get(flag) for flag in ("ZF", "CF", "OF")):
                self._flag_ops.add(op)

    def stats(self) -> dict[str, Any]:
        return {
            "states_count": len(self.states),
            "grammar_count": len(self.grammar),
            "flows_count": len(self.flows),
            "flag_ops": sorted(self._flag_ops),
            "invalid_forms_count": len(self._invalid_forms),
        }

    def validate_form(self, op: str, form: str | None = None) -> tuple[bool, str | None]:
        op_u = op.upper()
        if form and (op_u, form) in self._invalid_forms:
            return False, self._invalid_forms[(op_u, form)]
        return True, None

    def rank_ops(self, ops: list[str], *, prefer_flag_change: bool = False) -> list[str]:
        if not prefer_flag_change:
            return list(ops)
        return sorted(ops, key=lambda op: (0 if op.upper() in self._flag_ops else 1, op))

    def get_flows(self) -> list[dict[str, Any]]:
        return list(self.flows)


if __name__ == "__main__":
    """Tek başına çalıştırıldığında tüm metodları test eder."""
    import json as _json

    adapter = X64DatasetAdapter()

    print("=== X64DatasetAdapter Tek Başına Test ===\n")

    # 1. stats()
    print("1. stats():")
    s = adapter.stats()
    for k, v in s.items():
        print(f"   {k}: {v}")
    print()

    # 2. validate_form()
    print("2. validate_form():")
    test_cases = [
        ("MOV", "REG,REG"),
        ("MOV", "[MEM],[MEM]"),
        ("ADD", "IMM,REG"),
        ("ADD", "REG,IMM"),
        ("POP", "IMM"),
        ("POP", "REG"),
        ("LEA", "REG,REG"),
        ("LEA", "REG,[MEM]"),
        ("MOVSX", "REG8,REG64"),
        ("MOVSX", "REG64,REG8"),
        ("PUSH", "NO_ARG"),
        ("PUSH", "REG64"),
    ]
    for op, form in test_cases:
        gecerli, fix = adapter.validate_form(op, form)
        durum = "GEÇERLİ" if gecerli else f"GEÇERSİZ (fix: {fix})"
        print(f"   {op} {form}: {durum}")
    print()

    # 3. rank_ops()
    print("3. rank_ops():")
    ops_list = ["MOV", "ADD", "CMP", "TEST", "SHL", "NOP"]
    print(f"   prefer_flag_change=False: {adapter.rank_ops(ops_list)}")
    print(f"   prefer_flag_change=True:  {adapter.rank_ops(ops_list, prefer_flag_change=True)}")
    print()

    # 4. get_flows()
    print("4. get_flows():")
    flows = adapter.get_flows()
    print(f"   Toplam akış sayısı: {len(flows)}")
    for f in flows:
        print(f"   - {f.get('id', '?')}: {' -> '.join(f.get('seq', []))}")
    print()

    # 5. reload()
    print("5. reload():")
    adapter.reload()
    s2 = adapter.stats()
    print(f"   Yeniden yüklendikten sonra stats: {s2}")
    print()

    print("=== Tüm testler tamamlandı ===")
