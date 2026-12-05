"""名称与辖区归一化（纯函数，标准库实现）。

目标：让 "ACME CO., LTD."、"Acme Company Limited"、"ＡＣＭＥ ＬＴＤ" 归一到同一形态，
同时保留可解释性——归一化规则集中在本文件，不散落到服务层。
"""

from __future__ import annotations

import re
import unicodedata

_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_NON_WORD_RE = re.compile(r"[^0-9a-z\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")
_SPACE_RE = re.compile(r"\s+")

# 只剥离“法律实体形式”后缀，不剥离集团/控股等业务词，避免把 "XX Group" 误并。
_LEGAL_SUFFIX_WORDS = frozenset(
    {
        "ab",
        "ag",
        "aps",
        "as",
        "bv",
        "co",
        "company",
        "corp",
        "corporation",
        "gmbh",
        "inc",
        "incorporated",
        "kg",
        "kk",
        "limited",
        "llc",
        "llp",
        "lp",
        "ltd",
        "nv",
        "oy",
        "plc",
        "pte",
        "pvt",
        "pty",
        "sa",
        "sarl",
        "sas",
        "se",
        "sl",
        "spa",
        "srl",
        "sro",
        "spzoo",
    }
)
_LEGAL_SUFFIX_CJK = ("股份有限公司", "有限责任公司", "有限公司", "股份公司", "公司")

_COUNTRY_ALIASES: dict[str, str] = {
    "中国": "CN",
    "中华人民共和国": "CN",
    "china": "CN",
    "mainland china": "CN",
    "中国大陆": "CN",
    "香港": "HK",
    "hong kong": "HK",
    "hk": "HK",
    "台湾": "TW",
    "台灣": "TW",
    "taiwan": "TW",
    "澳门": "MO",
    "澳門": "MO",
    "macau": "MO",
    "macao": "MO",
    "新加坡": "SG",
    "singapore": "SG",
    "美国": "US",
    "美國": "US",
    "usa": "US",
    "united states": "US",
    "united states of america": "US",
    "英国": "GB",
    "英國": "GB",
    "uk": "GB",
    "united kingdom": "GB",
    "great britain": "GB",
    "england": "GB",
    "日本": "JP",
    "japan": "JP",
    "韩国": "KR",
    "韓國": "KR",
    "南韩": "KR",
    "south korea": "KR",
    "korea": "KR",
    "republic of korea": "KR",
    "德国": "DE",
    "germany": "DE",
    "法国": "FR",
    "france": "FR",
    "荷兰": "NL",
    "netherlands": "NL",
    "瑞士": "CH",
    "switzerland": "CH",
    "澳大利亚": "AU",
    "australia": "AU",
    "加拿大": "CA",
    "canada": "CA",
}
_ISO2_RE = re.compile(r"^([a-z]{2})(?:-[a-z0-9]{1,3})?$")
_ISO_COUNTRIES = frozenset(
    "AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ "
    "CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR "
    "GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP "
    "KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT "
    "MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW "
    "SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG "
    "UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW".split()
)


def normalize_name(raw: str | None) -> str:
    """归一化实体名：NFKC → casefold → 去标点 → 去法律后缀。

    中文名额外去掉空格（GLEIF 与名单表的空格习惯不一致）。
    """
    if not raw:
        return ""
    text = unicodedata.normalize("NFKC", str(raw)).casefold().strip()
    if not text:
        return ""
    text = text.replace("&", " and ")
    text = _NON_WORD_RE.sub(" ", text)
    text = _SPACE_RE.sub(" ", text).strip()
    if not text:
        return ""

    if _CJK_RE.search(text):
        text = text.replace(" ", "")
        for suffix in _LEGAL_SUFFIX_CJK:
            while text.endswith(suffix) and len(text) > len(suffix):
                text = text[: -len(suffix)]
        return text

    words = [word for word in text.split(" ") if word]
    while len(words) > 1 and words[-1].rstrip(".") in _LEGAL_SUFFIX_WORDS:
        words.pop()
    return " ".join(words)


def blocking_keys(norm_name: str, limit: int = 6) -> list[str]:
    """候选阻塞键：用于本地索引前缀检索，避免全表扫描。

    拉丁名取整体前 4 字符 + 各词前 4 字符；中文名取前 2/3/4 字符。
    返回去重后的短列表，调用方负责拼 SQL 前缀条件。
    """
    if not norm_name:
        return []
    if _CJK_RE.search(norm_name):
        candidates = [norm_name[:4], norm_name[:3], norm_name[:2]]
    else:
        tokens = [token for token in norm_name.split(" ") if token]
        candidates = [norm_name[:4]]
        candidates.extend(token[:4] for token in tokens if len(token) >= 2)

    keys: list[str] = []
    for key in candidates:
        if len(key) < 2 or key in keys:
            continue
        keys.append(key)
        if len(keys) >= limit:
            break
    return keys


def normalize_country(raw: str | None) -> str | None:
    """辖区归一化为 ISO 3166-1 alpha-2；无法识别返回 None（视为未填写）。"""
    if not raw:
        return None
    text = unicodedata.normalize("NFKC", str(raw)).strip().casefold()
    if not text:
        return None
    text = _SPACE_RE.sub(" ", text)
    alias = _COUNTRY_ALIASES.get(text)
    if alias:
        return alias
    matched = _ISO2_RE.match(text)
    if matched and matched.group(1).upper() in _ISO_COUNTRIES:
        return matched.group(1).upper()
    return None


def valid_lei(value: str | None) -> bool:
    """ISO 17442：20位大写字母数字及ISO 7064 MOD 97-10校验。"""
    if not value or not re.fullmatch(r"[A-Z0-9]{18}[0-9]{2}", value):
        return False
    digits = "".join(str(ord(char) - 55) if char.isalpha() else char for char in value)
    return int(digits) % 97 == 1


def is_cjk(text: str) -> bool:
    """是否包含 CJK 字符。"""
    return bool(_CJK_RE.search(text))
