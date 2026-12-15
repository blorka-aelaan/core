import json
from pathlib import Path

def validate_jsonl(path: str, required_keys: list[str]) -> list[dict]:
    records = []
    seen = set()
    for idx, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        obj = json.loads(line)
        missing = [k for k in required_keys if k not in obj]
        if missing:
            raise ValueError(f"{path}:{idx} eksik alanlar: {missing}")
        sig = json.dumps(obj, sort_keys=True, ensure_ascii=False)
        if sig not in seen:
            seen.add(sig)
            records.append(obj)
    return records
