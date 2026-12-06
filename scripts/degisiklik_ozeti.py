#!/usr/bin/env python3
"""Eski ve yeni MEB CSV'lerini kurum_kodu üzerinden karşılaştırır."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

# Çekim tarihi her çalıştırmada değişir; kurum bilgisi karşılaştırmasına dahil etme.
INFO_COLUMNS = (
    "il", "ilce", "okul_adi", "okul_turu", "web_sitesi", "adres", "telefon", "harita"
)


def read_csv(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"kurum_kodu", *INFO_COLUMNS}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"{path}: beklenen CSV sütunları bulunamadı")
        rows: dict[str, dict[str, str]] = {}
        for row in reader:
            code = (row.get("kurum_kodu") or "").strip()
            if not code:
                raise ValueError(f"{path}: kurum_kodu boş olan satır var")
            if code in rows:
                raise ValueError(f"{path}: yinelenen kurum_kodu {code}")
            rows[code] = row
    return rows


def label(row: dict[str, str]) -> str:
    return f"{row.get('okul_adi', '').strip()} (`{row['kurum_kodu']}`)"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("eski", type=Path)
    parser.add_argument("yeni", type=Path)
    parser.add_argument("--limit", type=int, default=10, help="her liste için en çok kaç kurum gösterilsin")
    parser.add_argument("--output", type=Path, help="Markdown dosyasına yaz (varsayılan: stdout)")
    parser.add_argument("--github-output", type=Path, help="has_changes çıktısını GitHub Actions output dosyasına yaz")
    args = parser.parse_args()

    old, new = read_csv(args.eski), read_csv(args.yeni)
    added_codes = sorted(new.keys() - old.keys())
    removed_codes = sorted(old.keys() - new.keys())
    changed_codes = sorted(
        code for code in old.keys() & new.keys()
        if any(old[code].get(col, "") != new[code].get(col, "") for col in INFO_COLUMNS)
    )

    def section(title: str, codes: list[str], rows: dict[str, dict[str, str]]) -> list[str]:
        lines = [f"### {title}: {len(codes)}"]
        if not codes:
            return lines + ["- Yok"]
        lines.extend(f"- {label(rows[code])}" for code in codes[: max(0, args.limit)])
        if len(codes) > args.limit:
            lines.append(f"- … ve {len(codes) - args.limit} kurum daha")
        return lines

    lines = ["## Aylık okul listesi değişiklik özeti", "",
             "Kurum bilgileri karşılaştırıldı; `cekim_tarihi` değişikliği sayılmadı.", "",
             *section("Eklenen kurum", added_codes, new), "",
             *section("Kaldırılan kurum", removed_codes, old), "",
             *section("Bilgisi değişen kurum", changed_codes, new), "",
             "---", "",
             "Workflow'un PR açabilmesi için **Settings > Actions > General** altında "
             "**Allow GitHub Actions to create and approve pull requests** seçeneği açık olmalıdır.", ""]
    result = "\n".join(lines)
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result)
    if args.github_output:
        has_changes = bool(added_codes or removed_codes or changed_codes)
        with args.github_output.open("a", encoding="utf-8") as f:
            f.write(f"has_changes={'true' if has_changes else 'false'}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
