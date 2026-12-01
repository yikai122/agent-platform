"""拉取 GLEIF 中国辖区实体子集，供规则基线评测使用。

数据为公开主数据（LEI），仅取名称、别名、辖区与状态，不落任何客户数据。
用法（在 backend 目录）：python -m app.plugin.module_verify.eval.gleif_fetch
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import httpx

BASE_URL = "https://api.gleif.org/api/v1/lei-records"
OUT_FILE = Path(__file__).parent / "data" / "gleif_cn_1000.json"
PAGE_SIZE = 200
PAGES = 5


def fetch() -> list[dict]:
    records: list[dict] = []
    with httpx.Client(timeout=30.0) as client:
        for page in range(1, PAGES + 1):
            resp = client.get(
                BASE_URL,
                params={
                    "filter[entity.jurisdiction]": "CN",
                    "page[size]": PAGE_SIZE,
                    "page[number]": page,
                },
            )
            resp.raise_for_status()
            for item in resp.json().get("data", []):
                attrs = item["attributes"]
                entity = attrs["entity"]
                records.append(
                    {
                        "lei": attrs["lei"],
                        "legal_name": entity["legalName"]["name"],
                        "other_names": [
                            n["name"] for n in entity.get("otherNames", []) if n.get("name")
                        ],
                        "country": entity.get("jurisdiction") or "CN",
                        "status": entity.get("status"),
                    }
                )
            time.sleep(0.2)
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    return records


if __name__ == "__main__":
    result = fetch()
    print(f"fetched={len(result)} -> {OUT_FILE}")
