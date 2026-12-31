#!/usr/bin/env python3
"""Local, deterministic proxy scorer + integrity guard for 中英双轨论文降AIGC.

This script does NOT call CNKI, Wanfang, VIP, Turnitin, GPTZero, or any other
detector. Its score is a transparent local proxy built from observable writing
features. Use it to compare the same document before and after an edit, and
record official detector numbers separately when the user supplies them.

Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import statistics
import sys
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable
import xml.etree.ElementTree as ET


VERSION = "1.2.0"
REPORT_TITLE = "AI 率看板"
PROXY_NOTE = "本地代理分，仅用于同一篇文本的前后对照；不等同于知网、万方、维普、Turnitin、GPTZero 等官方结果。"

WEIGHTS = {
    "template_lexical": 0.30,
    "template_syntax": 0.20,
    "rhythm_uniformity": 0.15,
    "structure_symmetry": 0.15,
    "punctuation_overuse": 0.10,
    "inflation": 0.10,
}

DIM_LABELS = {
    "template_lexical": "模板词 / 套话",
    "template_syntax": "AI 句式",
    "rhythm_uniformity": "句长节奏均匀度",
    "structure_symmetry": "段落 / 结构对称",
    "punctuation_overuse": "标点过密",
    "inflation": "意义拔高",
}

# ---------------------------------------------------------------------------
# Lexicons: phrase -> weight (0..1). They are heuristics, not ownership proof.
# ---------------------------------------------------------------------------

ZH_LEXICAL: dict[str, float] = {
    "值得注意的是": 1.0,
    "综上所述": 1.0,
    "总而言之": 1.0,
    "由此可见": 0.9,
    "毋庸置疑": 0.9,
    "不可否认": 0.8,
    "在当今这个": 0.9,
    "在当今": 0.7,
    "随着时代的发展": 0.9,
    "随着科技的不断发展": 0.9,
    "在新时代": 0.5,
    "与此同时": 0.6,
    "在此基础上": 0.6,
    "从某种意义上说": 0.5,
    "众所周知": 0.7,
    "不难发现": 0.7,
    "显而易见": 0.6,
    "需要指出的是": 0.7,
    "应该看到": 0.5,
    "必须清醒地认识到": 0.9,
    "我们要清醒地认识到": 1.0,
    "不仅": 0.25,
    "而是": 0.2,
    "赋能": 0.6,
    "助力": 0.5,
    "抓手": 0.7,
    "闭环": 0.7,
    "底层逻辑": 0.8,
    "新动能": 0.8,
    "新优势": 0.7,
    "新篇章": 0.8,
    "新征程": 0.7,
    "未来可期": 0.9,
    "注入活力": 0.7,
    "注入新的活力": 0.8,
    "提供有力支撑": 0.8,
    "提供有力保障": 0.8,
    "奠定坚实基础": 0.8,
    "重要课题": 0.4,
    "重要议题": 0.4,
    "全新机遇": 0.6,
    "深刻变革": 0.7,
    "深刻改变": 0.6,
    "前所未有的": 0.6,
    "全方位的": 0.5,
    "多维度": 0.5,
    "多角度": 0.4,
    "系统性": 0.4,
    "整体性": 0.3,
    "协同性": 0.3,
    "高质量发展": 0.6,
    "提质增效": 0.7,
    "深度融合": 0.6,
    "融合发展": 0.4,
    "持续发力": 0.7,
    "精准发力": 0.7,
    "组合拳": 0.7,
    "着力点": 0.4,
    "落脚点": 0.4,
    "战略高度": 0.7,
    "全局高度": 0.6,
    "长效机制": 0.5,
    "良性循环": 0.5,
    "重要支撑": 0.5,
    "核心引擎": 0.6,
    "关键一环": 0.5,
    "必由之路": 0.7,
    "生动实践": 0.7,
    "时代课题": 0.7,
    "现实课题": 0.5,
    "历史方位": 0.6,
    "使命担当": 0.7,
    "价值意蕴": 0.6,
    "路径选择": 0.4,
    "优化路径": 0.4,
    "发展格局": 0.4,
    "生态系统": 0.35,
    "生态": 0.2,
    "范式": 0.35,
    "维度": 0.25,
}

EN_LEXICAL: dict[str, float] = {
    "it is worth noting": 1.0,
    "it is important to note": 1.0,
    "it is important to emphasize": 0.9,
    "it should be emphasized": 0.9,
    "it is essential to": 0.5,
    "in recent years": 0.8,
    "in today's rapidly evolving": 1.0,
    "in the ever-evolving": 0.9,
    "with the rapid development of": 0.9,
    "with the rapid advancement of": 0.9,
    "as an emerging": 0.5,
    "more than just": 0.6,
    "moreover": 0.45,
    "furthermore": 0.45,
    "additionally": 0.4,
    "notably": 0.35,
    "importantly": 0.4,
    "in conclusion": 0.7,
    "to sum up": 0.7,
    "overall": 0.25,
    "it is evident that": 0.7,
    "these findings underscore": 0.8,
    "these findings highlight": 0.7,
    "the results demonstrate": 0.4,
    "plays a crucial role": 0.9,
    "plays a pivotal role": 0.9,
    "plays a vital role": 0.8,
    "plays a key role": 0.6,
    "serves as": 0.6,
    "stands as": 0.6,
    "a testament to": 0.9,
    "testament to": 0.7,
    "paving the way": 0.9,
    "pave the way": 0.9,
    "sheds light on": 0.9,
    "shed light on": 0.9,
    "delve into": 0.9,
    "delves into": 0.9,
    "delving into": 0.9,
    "not only": 0.35,
    "not just": 0.3,
    "not merely": 0.4,
    "a wide range of": 0.4,
    "a broad range of": 0.4,
    "a wide array of": 0.5,
    "cutting-edge": 0.7,
    "game-changer": 0.8,
    "seamless": 0.6,
    "robust": 0.35,
    "comprehensive": 0.3,
    "holistic": 0.45,
    "multifaceted": 0.6,
    "nuanced": 0.4,
    "intricate": 0.6,
    "tapestry": 0.9,
    "landscape": 0.3,
    "realm": 0.7,
    "paradigm": 0.45,
    "foster": 0.45,
    "fosters": 0.45,
    "fostering": 0.45,
    "leverage": 0.55,
    "leveraging": 0.55,
    "leveraged": 0.55,
    "showcase": 0.5,
    "showcases": 0.5,
    "showcasing": 0.5,
    "underscore": 0.55,
    "underscores": 0.55,
    "underscoring": 0.55,
    "illuminate": 0.6,
    "illuminates": 0.6,
    "bolster": 0.5,
    "bolsters": 0.5,
    "bolstered": 0.5,
    "transformative": 0.7,
    "revolutionary": 0.8,
    "groundbreaking": 0.8,
    "unprecedented": 0.7,
    "synergy": 0.6,
    "empower": 0.5,
    "empowers": 0.5,
    "empowering": 0.5,
    "unlock": 0.45,
    "unlocks": 0.45,
    "unlocking": 0.45,
    "elevate": 0.4,
    "elevates": 0.4,
    "streamline": 0.4,
    "streamlines": 0.4,
    "drive meaningful change": 0.7,
    "pivotal": 0.6,
    "crucial": 0.45,
    "vital": 0.4,
}

ZH_INFLATION: dict[str, float] = {
    "至关重要": 1.0,
    "举足轻重": 0.9,
    "不可忽视": 0.8,
    "不容忽视": 0.8,
    "具有重要意义": 0.8,
    "重要的理论意义": 0.9,
    "重要的实践价值": 0.8,
    "深远影响": 0.8,
    "深远意义": 0.8,
    "前所未有": 0.8,
    "里程碑": 0.9,
    "历史性": 0.7,
    "根本性": 0.6,
    "决定性": 0.7,
    "显著提升": 0.6,
    "极大提高": 0.6,
    "全面提升": 0.5,
    "全面实现": 0.6,
    "深刻改变": 0.6,
    "深刻变革": 0.6,
    "强劲动力": 0.7,
    "强大动力": 0.6,
    "注入新的动能": 0.8,
    "注入新动能": 0.8,
    "新的机遇": 0.4,
    "广阔前景": 0.6,
    "光明前景": 0.6,
    "有力保障": 0.5,
    "坚实基础": 0.5,
    "战略支撑": 0.6,
    "核心要义": 0.6,
    "本质要求": 0.6,
    "根本遵循": 0.6,
    "行动指南": 0.5,
    "重要引擎": 0.5,
    "关键力量": 0.5,
    "高素质人才": 0.4,
    "适应未来社会": 0.5,
}

EN_INFLATION: dict[str, float] = {
    "crucial": 0.7,
    "pivotal": 0.85,
    "vital": 0.65,
    "paramount": 0.9,
    "remarkable": 0.8,
    "remarkably": 0.7,
    "groundbreaking": 0.9,
    "transformative": 0.9,
    "revolutionary": 0.9,
    "unprecedented": 0.85,
    "seamless": 0.75,
    "seamlessly": 0.75,
    "robust": 0.5,
    "comprehensive": 0.45,
    "cutting-edge": 0.75,
    "game-changing": 0.85,
    "tapestry": 0.9,
    "testament": 0.8,
    "underscore": 0.65,
    "underscores": 0.65,
    "underscoring": 0.65,
    "showcase": 0.65,
    "showcases": 0.65,
    "showcasing": 0.65,
    "leverage": 0.6,
    "leveraging": 0.6,
    "foster": 0.5,
    "fostering": 0.5,
    "intricate": 0.7,
    "realm": 0.75,
    "paradigm": 0.6,
    "illuminate": 0.65,
    "illuminates": 0.65,
    "bolster": 0.6,
    "bolsters": 0.6,
    "multifaceted": 0.8,
    "nuanced": 0.5,
    "holistic": 0.6,
    "synergy": 0.7,
    "empower": 0.65,
    "empowers": 0.65,
    "empowering": 0.65,
    "unlock": 0.55,
    "unlocks": 0.55,
    "unlocking": 0.55,
    "elevate": 0.55,
    "streamline": 0.45,
    "delve": 0.9,
    "delves": 0.9,
    "delving": 0.9,
    "wide range of": 0.35,
    "substantial": 0.3,
    "significantly": 0.35,
    "invaluable": 0.75,
    "indispensable": 0.7,
    "reimagine": 0.65,
    "redefine": 0.65,
    "unleash": 0.7,
    "unleashes": 0.7,
    "unleashing": 0.7,
    "harness": 0.5,
    "harnessing": 0.5,
}

ZH_SYNTAX: list[tuple[str, float, str]] = [
    (r"不是[^。！？\n]{0,24}而是", 1.0, "不是…而是"),
    (r"并非[^。！？\n]{0,24}而是", 1.0, "并非…而是"),
    (r"不仅[^。！？\n]{0,30}(?:而且|还|更|也|又)", 0.8, "不仅…而且/还"),
    (r"随着[^。！？\n]{0,30}(?:发展|进步|推进|深入|普及|兴起)", 0.8, "随着…发展"),
    (r"随着[^。！？\n]{0,24}不断", 0.6, "随着…不断"),
    (r"在[^。！？\n]{0,18}(?:背景|时代|形势|环境|浪潮)下", 0.7, "在…背景下"),
    (r"在[^。！？\n]{0,16}的(?:推动|引领|带动|支撑|影响)下", 0.6, "在…推动下"),
    (r"为[^。！？\n]{0,28}(?:提供|奠定|注入|带来)[^。！？\n]{0,10}(?:支撑|基础|动力|保障|活力|动能)", 0.9, "为…提供/奠定…"),
    (r"具有[^。！？\n]{0,12}(?:重要|深远|重大)(?:的)?(?:意义|影响|价值)", 0.8, "具有重要…意义"),
    (r"是[^。！？\n]{0,12}的(?:必然要求|根本保障|重要支撑|核心要义|本质要求|必由之路)", 0.8, "是…的必然要求"),
    (r"以[^。！？\n]{0,14}为(?:核心|抓手|导向|引领|目标|重点|依托)", 0.6, "以…为核心"),
    (r"既[^。！？\n]{0,20}又", 0.55, "既…又"),
    (r"一方面[^。！？\n]{0,50}另一方面", 0.8, "一方面…另一方面"),
    (r"无论[^。！？\n]{0,30}(?:都|还是)", 0.45, "无论…都"),
    (r"从[^。！？\n]{0,12}到[^。！？\n]{0,12}，", 0.35, "从…到…"),
    (r"实现了从[^。！？\n]{0,16}到[^。！？\n]{0,16}的(?:转变|跨越|跃升)", 0.8, "实现从…到…的跃升"),
    (r"要[^。！？\n]{0,16}，?更要", 0.55, "要…更要"),
    (r"不是[^。！？\n]{0,16}，?是", 0.7, "不是…是…"),
    (r"既是[^。！？\n]{0,20}也是", 0.5, "既是…也是"),
    (r"只有[^。！？\n]{0,24}才能", 0.45, "只有…才能"),
]

EN_SYNTAX: list[tuple[str, float, str]] = [
    (r"\bnot\s+(?:just|only|merely)\b[^.!?\n]{0,70}\bbut\b", 0.85, "not just/only … but"),
    (r"\bnot\b[^.!?\n]{0,45}\bbut rather\b", 0.85, "not … but rather"),
    (r"\b(?:serves?|stands?) as\b", 0.65, "serves/stands as"),
    (r"\bplays? an? (?:crucial|pivotal|vital|key|important) role\b", 0.9, "plays a … role"),
    (r"\bpav(?:e|es|ed|ing) the way\b", 0.9, "pave the way"),
    (r"\bshed(?:s|ding)? light on\b", 0.9, "shed light on"),
    (r"\b(?:delve|delves|delving|delved) into\b", 0.9, "delve into"),
    (r"\bin (?:today's|the) (?:rapidly )?(?:evolving|changing|modern) (?:landscape|world|era)\b", 0.9, "in today's evolving landscape"),
    (r"\bwith the rapid development of\b", 0.9, "with the rapid development of"),
    (r"\bin recent years\b", 0.7, "in recent years"),
    (r"\bit is (?:worth|important|necessary|essential) to (?:note|emphasize|mention|highlight)\b", 0.9, "it is worth noting"),
    (r"\bit should be (?:emphasized|noted|highlighted)\b", 0.9, "it should be emphasized"),
    (r"\bthe fact that\b", 0.35, "the fact that"),
    (r"\bnot only\b[^.!?\n]{0,90}\bbut also\b", 0.8, "not only … but also"),
    (r"\b(?:this|that) (?:is|represents) (?:not merely|more than)\b", 0.7, "is more than"),
    (r"\b(?:a|the) (?:testament|cornerstone|pillar) (?:to|of)\b", 0.8, "a testament/cornerstone to"),
    (r"\b(?:usher|chart|open)(?:s|ed|ing)? (?:in )?(?:a new )?(?:era|chapter|paradigm)\b", 0.8, "usher in a new era"),
    (r"\b(?:unlock|unleash|harness)(?:s|ed|ing)? the (?:power|potential|full potential) of\b", 0.8, "unlock the potential of"),
    (r"\bwhether\b[^.!?\n]{0,45}\bor\b[^.!?\n]{0,25}\b(?:or both|both)\b", 0.4, "whether … or both"),
    (r"\bnot merely\b[^.!?\n]{0,40}\bbut\b", 0.8, "not merely … but"),
    (r"\bboth\b[^.!?\n]{0,30}\band\b[^.!?\n]{0,30}\bas well as\b", 0.4, "both … and … as well as"),
]


# ---------------------------------------------------------------------------
# Text loading and normalisation
# ---------------------------------------------------------------------------


def read_text_file(path: str | Path) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"文件不存在: {p}")
    if p.suffix.lower() == ".docx":
        with zipfile.ZipFile(p) as zf:
            xml = zf.read("word/document.xml")
        root = ET.fromstring(xml)
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paragraphs: list[str] = []
        for para in root.findall(".//w:p", ns):
            chunks = [t.text or "" for t in para.findall(".//w:t", ns)]
            if chunks:
                paragraphs.append("".join(chunks))
        return "\n".join(paragraphs)
    return p.read_text(encoding="utf-8-sig", errors="replace")


REF_HEADING_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:references|bibliography|works cited|参考文献|参考资料|引用文献)\s*[:：]?\s*$",
    re.IGNORECASE,
)
HEADING_RE = re.compile(r"^\s*#{1,6}\s+")
BULLET_RE = re.compile(r"^\s*(?:[-*+•]|\d+[.)、])\s+")
CODE_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((?:https?://|mailto:)[^)]*\)")
URL_RE = re.compile(r"https?://\S+|\b10\.\d{4,9}/\S+")
NUMERIC_CITATION_RE = re.compile(r"\[\s*\d+(?:\s*[,;\-–—]\s*\d+)*\s*\]")


def strip_prose(text: str) -> str:
    """Return prose used for the proxy score, excluding reference lists/code/links."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = CODE_FENCE_RE.sub("", text)
    lines = text.split("\n")
    kept: list[str] = []
    for line in lines:
        if REF_HEADING_RE.match(line):
            break
        if HEADING_RE.match(line):
            # Markdown headings are structural labels, not scored prose.
            continue
        line = re.sub(r"`([^`]*)`", r"\1", line)
        line = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", line)
        line = MD_LINK_RE.sub(r"\1", line)
        line = URL_RE.sub("", line)
        line = NUMERIC_CITATION_RE.sub("", line)
        line = line.replace("**", "").replace("__", "")
        line = BULLET_RE.sub("", line)
        kept.append(line)
    return "\n".join(kept).strip()


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", text))


def latin_words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*", text)


def detect_language(text: str, override: str = "auto") -> dict[str, Any]:
    prose = strip_prose(text)
    cjk = cjk_count(prose)
    words = latin_words(prose)
    mixed = cjk >= 30 and len(words) >= 25 and 0.15 <= cjk / max(1, cjk + 2 * len(words)) <= 0.85
    if override in {"zh", "en"}:
        lang = override
    else:
        lang = "zh" if cjk >= 20 and cjk / max(1, cjk + 2 * len(words)) >= 0.5 else "en"
    return {"lang": lang, "cjk": cjk, "latin_words": len(words), "mixed": mixed, "prose": prose}


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def cv(vals: list[float]) -> float | None:
    if len(vals) < 2:
        return None
    mean = sum(vals) / len(vals)
    if mean <= 0:
        return None
    return statistics.pstdev(vals) / mean


def token_units(text: str, lang: str) -> int:
    if lang == "zh":
        return cjk_count(text) + len(latin_words(text))
    return len(latin_words(text))


def split_sentences(prose: str, lang: str) -> list[str]:
    if lang == "zh":
        parts = re.split(r"(?<=[。！？!?])|\n+", prose)
    else:
        parts = re.split(r"(?<=[.!?])\s+|\n+", prose)
    sentences: list[str] = []
    for p in parts:
        p = BULLET_RE.sub("", p).strip()
        if p and token_units(p, lang) >= 2:
            sentences.append(p)
    return sentences


def paragraphs(prose: str, lang: str) -> tuple[list[str], list[str]]:
    blocks = [b.strip() for b in re.split(r"\n\s*\n", prose) if b.strip()]
    if len(blocks) == 1 and "\n" in blocks[0]:
        lines = [ln.strip() for ln in blocks[0].split("\n") if ln.strip()]
        if len(lines) > 1:
            blocks = lines
    prose_paras: list[str] = []
    bullets: list[str] = []
    for b in blocks:
        lines = [ln.strip() for ln in b.split("\n") if ln.strip()]
        if not lines:
            continue
        bullet_lines = [ln for ln in lines if BULLET_RE.match(ln)]
        bullets.extend(BULLET_RE.sub("", ln) for ln in bullet_lines)
        if len(bullet_lines) * 2 >= len(lines):
            continue
        cleaned = " ".join(BULLET_RE.sub("", ln) for ln in lines)
        if token_units(cleaned, lang) >= 8:
            prose_paras.append(cleaned)
    return prose_paras, bullets


def _term_count(text: str, term: str, lang: str) -> int:
    if lang == "zh":
        return text.count(term)
    pattern = r"(?<![A-Za-z])" + re.escape(term).replace(r"\ ", r"\s+") + r"(?![A-Za-z])"
    return len(re.findall(pattern, text, flags=re.IGNORECASE))


def weighted_hits(text: str, lexicon: dict[str, float], lang: str) -> tuple[float, list[dict[str, Any]]]:
    total = 0.0
    hits: list[dict[str, Any]] = []
    for term, weight in lexicon.items():
        c = _term_count(text, term, lang)
        if c:
            total += c * weight
            hits.append({"term": term, "count": c, "weight": weight, "weighted": round(c * weight, 2)})
    hits.sort(key=lambda h: (-h["weighted"], h["term"]))
    return total, hits


def regex_hits(text: str, patterns: Iterable[tuple[str, float, str]], flags: int = 0) -> tuple[float, list[dict[str, Any]]]:
    total = 0.0
    hits: list[dict[str, Any]] = []
    for pattern, weight, label in patterns:
        matches = re.findall(pattern, text, flags=flags)
        c = len(matches) if isinstance(matches, list) else 0
        if c:
            total += c * weight
            hits.append({"pattern": label, "count": c, "weight": weight, "weighted": round(c * weight, 2)})
    hits.sort(key=lambda h: (-h["weighted"], h["pattern"]))
    return total, hits


def density_score(weighted: float, units: int, k: float) -> float:
    if units <= 0 or weighted <= 0:
        return 0.0
    density = weighted * 100.0 / units  # weighted hits per 100 units
    return round(100.0 * (1.0 - math.exp(-density / k)), 1)


def _punctuation_score(text: str, lang: str, units: int) -> tuple[float, dict[str, Any]]:
    if lang == "zh":
        em = len(re.findall(r"——|—", text))
        semi = text.count("；") + text.count(";")
        colon = text.count("：") + text.count(":")
        # allowances per 100 CJK/word units
        settings = {
            "破折号": (em, 0.20, 1.30),
            "分号": (semi, 0.65, 2.20),
            "冒号": (colon, 1.20, 2.80),
        }
    else:
        em = len(re.findall(r"—|--", text))
        semi = text.count(";")
        colon = text.count(":")
        settings = {
            "em dash": (em, 0.30, 1.60),
            "semicolon": (semi, 1.20, 3.00),
            "colon": (colon, 1.50, 3.20),
        }
    subs: dict[str, float] = {}
    for name, (count, allow, span) in settings.items():
        density = count * 100.0 / max(1, units)
        subs[name] = round(clamp((density - allow) / span) * 100.0, 1)
    detail = {
        "subscores": subs,
        "counts": {("破折号" if lang == "zh" else "em_dash"): em, "semicolon": semi, "colon": colon},
        "per_100_units": {
            ("破折号" if lang == "zh" else "em_dash"): round(em * 100.0 / max(1, units), 2),
            "semicolon": round(semi * 100.0 / max(1, units), 2),
            "colon": round(colon * 100.0 / max(1, units), 2),
        },
    }
    return round(max(subs.values()) if subs else 0.0, 1), detail


def _structure_metrics(
    prose: str,
    sentences: list[str],
    paras: list[str],
    bullets: list[str],
    lang: str,
) -> tuple[float, dict[str, Any]]:
    # Paragraph symmetry
    par_lens = [token_units(p, lang) for p in paras]
    par_cv = cv(par_lens) if len(par_lens) >= 3 else None
    par_score = clamp((0.50 - par_cv) / 0.45) * 100.0 if par_cv is not None else 0.0

    # Repeated sentence openers
    if lang == "zh":
        openers = []
        for s in sentences:
            chars = re.findall(r"[\u3400-\u4dbf\u4e00-\u9fffA-Za-z0-9]+", s)
            openers.append(chars[0][:4] if chars else "")
    else:
        openers = []
        for s in sentences:
            ws = latin_words(s)
            openers.append(" ".join(w.lower() for w in ws[:2]))
    opener_counter = Counter(o for o in openers if o)
    repeated = sum(c for c in opener_counter.values() if c >= 2)
    opener_ratio = repeated / max(1, len(openers))
    opener_score = clamp(opener_ratio * 4.0) * 100.0 if len(sentences) >= 3 else 0.0

    # Explicit sequence markers
    if lang == "zh":
        seq_re = re.compile(
            r"(?:首先|其次|再次|然后|最后|第一|第二|第三|第四|其一|其二|其三|一方面|另一方面)[，,、：:]"
        )
        seq_count = len(seq_re.findall(prose))
        seq_density = seq_count * 1000.0 / max(1, token_units(prose, lang))
        seq_score = clamp(seq_density / 9.0) * 100.0
    else:
        seq_re = re.compile(
            r"(?:^|[.!?]\s+|\n)\s*(?:First|Second|Third|Fourth|Firstly|Secondly|Thirdly|Finally|Lastly|To begin with|In the first place|On the one hand|On the other hand)\b"
        )
        seq_count = len(seq_re.findall(prose))
        seq_density = seq_count * 1000.0 / max(1, token_units(prose, lang))
        seq_score = clamp(seq_density / 7.0) * 100.0

    # Symmetric bullets (only if present)
    bullet_cv = None
    bullet_score = 0.0
    if len(bullets) >= 3:
        bl = [token_units(b, lang) for b in bullets]
        bullet_cv = cv(bl)
        if bullet_cv is not None:
            bullet_score = clamp((0.35 - bullet_cv) / 0.35) * 100.0

    components: list[tuple[float, float]] = []
    if par_cv is not None:
        components.append((par_score, 0.35))
    if len(sentences) >= 3:
        components.append((opener_score, 0.30))
    components.append((seq_score, 0.25))
    if bullet_cv is not None:
        components.append((bullet_score, 0.10))
    total_w = sum(w for _, w in components)
    score = sum(s * w for s, w in components) / total_w if total_w else 0.0
    detail = {
        "paragraph_cv": round(par_cv, 3) if par_cv is not None else None,
        "paragraphs_scored": len(par_lens),
        "repeated_opener_ratio": round(opener_ratio, 3),
        "sequence_markers": seq_count,
        "sequence_density_per_1000": round(seq_density, 2),
        "bullet_count": len(bullets),
        "bullet_cv": round(bullet_cv, 3) if bullet_cv is not None else None,
        "subscores": {
            "paragraph": round(par_score, 1),
            "opener": round(opener_score, 1),
            "sequence": round(seq_score, 1),
            "bullets": round(bullet_score, 1),
        },
    }
    return round(score, 1), detail


ZH_HEDGE_RE = re.compile(
    r"可能|或许|也许|似乎|看似|大概|在一定程度上|在某种程度上|某种程度上|"
    r"有待进一步|尚需进一步|仍需进一步|需要进一步|尚待|不排除|不能排除|未必|不一定|仅供参考"
)
EN_HEDGE_RE = re.compile(
    r"\b(?:it is possible that|to some extent|in some cases|to a certain extent|"
    r"arguably|perhaps|possibly|potentially|maybe|somewhat|relatively|"
    r"may|might|could|seem|seems|seemed|appear|appears|appeared)\b",
    re.IGNORECASE,
)
ZH_BOILERPLATE: list[str] = [
    "仅供参考",
    "难免存在不足",
    "难免有不足之处",
    "不成熟之处",
    "由于作者水平有限",
    "由于笔者水平有限",
    "限于篇幅",
    "在此不再赘述",
    "敬请指正",
    "恳请指正",
    "有待进一步研究",
    "需要进一步研究",
    "仍需进一步研究",
    "尚需进一步研究",
    "有待后续研究",
    "抛砖引玉",
    "不当之处",
    "疏漏之处",
]
EN_BOILERPLATE: list[str] = [
    "it should be noted that",
    "it is important to note that",
    "it is worth noting that",
    "it is important to emphasize that",
    "it is worth emphasizing that",
    "further research is needed",
    "more research is needed",
    "limitations should be noted",
    "caution should be exercised",
    "it is beyond the scope of this paper",
]
ZH_ADDITIVE_RE = re.compile(r"此外|另外|同时|除此之外|另一方面|不仅如此|再者|进一步地|与此同时")
EN_ADDITIVE_RE = re.compile(
    r"\b(?:Additionally|Moreover|Furthermore|In addition|Besides|What is more|On the other hand)\b",
    re.IGNORECASE,
)


def focus_advisory(prose: str, lang: str, sentences: list[str], units: int) -> dict[str, Any]:
    """Non-scoring advisory for defensive hedging and dispersed additive phrasing.

    It is deliberately separate from the six-dimension proxy score: it is a
    writing-focus diagnostic, not an AIGC detector and not a hard guard.
    """
    hedge_re = ZH_HEDGE_RE if lang == "zh" else EN_HEDGE_RE
    stack_count = 0
    stacked_examples: list[dict[str, Any]] = []
    for s in sentences:
        markers = [m.group(0).lower() if lang == "en" else m.group(0) for m in hedge_re.finditer(s)]
        if len(markers) >= 2:
            stack_count += 1
            if len(stacked_examples) < 3:
                stacked_examples.append(
                    {"snippet": s[:96], "count": len(markers), "markers": markers[:8]}
                )

    boiler_terms = ZH_BOILERPLATE if lang == "zh" else EN_BOILERPLATE
    boiler_hits: list[dict[str, Any]] = []
    boiler_total = 0
    for term in boiler_terms:
        c = _term_count(prose, term, lang)
        if c:
            boiler_total += c
            boiler_hits.append({"term": term, "count": c})
    boiler_hits.sort(key=lambda h: (-h["count"], h["term"]))

    add_re = ZH_ADDITIVE_RE if lang == "zh" else EN_ADDITIVE_RE
    add_count = len(add_re.findall(prose))
    add_density = add_count * 1000.0 / max(1, units)

    advisories: list[str] = []
    if stack_count:
        advisories.append(
            f"有 {stack_count} 句堆叠了 ≥2 个防御性限定词：保留一次有证据的限定，删去叠用。"
        )
    if boiler_total >= 2:
        advisories.append(
            f"有 {boiler_total} 处空泛免责 / 套话式限定：保留真实局限，删去自我防御或重复。"
        )
    if add_density > 8.0:
        advisories.append(
            f"附加式过渡约 {add_density:.1f}/千字，偏分散：把并列的小点收拢到主论点下，必要时删去次要枝节。"
        )
    return {
        "defensive_stack_sentences": stack_count,
        "stacked_examples": stacked_examples,
        "boilerplate_total": boiler_total,
        "boilerplate_hits": boiler_hits,
        "additive_transitions": add_count,
        "additive_density_per_1000": round(add_density, 2),
        "advisories": advisories,
    }


def score_text(text: str, lang_override: str = "auto") -> dict[str, Any]:
    det = detect_language(text, lang_override)
    lang: str = det["lang"]
    prose: str = det["prose"]
    units = token_units(prose, lang)
    sents = split_sentences(prose, lang)
    paras, bullets = paragraphs(prose, lang)

    # Lexical
    lex = ZH_LEXICAL if lang == "zh" else EN_LEXICAL
    lex_weighted, lex_hits = weighted_hits(prose, lex, lang)
    lex_score = density_score(lex_weighted, units, 1.8 if lang == "zh" else 2.0)

    # Syntax
    syn_patterns = ZH_SYNTAX if lang == "zh" else EN_SYNTAX
    syn_weighted, syn_hits = regex_hits(prose, syn_patterns, flags=0 if lang == "zh" else re.IGNORECASE)
    syn_score = density_score(syn_weighted, units, 1.5 if lang == "zh" else 1.8)

    # Rhythm: lower CV => more uniform => higher proxy score.
    sent_lens = [token_units(s, lang) for s in sents]
    sent_cv = cv(sent_lens) if len(sent_lens) >= 2 else None
    rhythm_score = clamp((0.62 - sent_cv) / 0.42) * 100.0 if sent_cv is not None and len(sent_lens) >= 3 else 0.0
    rhythm_detail = {
        "sentence_count": len(sent_lens),
        "sentence_cv": round(sent_cv, 3) if sent_cv is not None else None,
        "mean_sentence_units": round(sum(sent_lens) / len(sent_lens), 2) if sent_lens else 0,
        "sentence_units": sent_lens[:80],
    }

    # Structure
    struct_score, struct_detail = _structure_metrics(prose, sents, paras, bullets, lang)

    # Punctuation
    punct_score, punct_detail = _punctuation_score(prose, lang, units)

    # Inflation
    infl = ZH_INFLATION if lang == "zh" else EN_INFLATION
    infl_weighted, infl_hits = weighted_hits(prose, infl, lang)
    infl_score = density_score(infl_weighted, units, 1.4 if lang == "zh" else 1.7)

    dims = {
        "template_lexical": lex_score,
        "template_syntax": syn_score,
        "rhythm_uniformity": round(rhythm_score, 1),
        "structure_symmetry": struct_score,
        "punctuation_overuse": punct_score,
        "inflation": infl_score,
    }
    total = round(sum(dims[k] * WEIGHTS[k] for k in WEIGHTS), 1)
    total = round(clamp(total / 100.0) * 100.0, 1)
    focus = focus_advisory(prose, lang, sents, units)

    if units < 100 or len(sents) < 3:
        confidence = "低"
    elif units < 400 or len(sents) < 8:
        confidence = "中"
    else:
        confidence = "高"

    return {
        "version": VERSION,
        "lang": lang,
        "mixed": det["mixed"],
        "score": total,
        "confidence": confidence,
        "units": units,
        "metrics": {
            "cjk": det["cjk"],
            "latin_words": det["latin_words"],
            "sentences": len(sents),
            "paragraphs": len(paras),
            "bullets": len(bullets),
        },
        "dimensions": {
            k: {"label": DIM_LABELS[k], "score": dims[k], "weight": WEIGHTS[k]}
            for k in WEIGHTS
        },
        "findings": {
            "lexical": {"weighted": round(lex_weighted, 2), "hits": lex_hits[:12]},
            "syntax": {"weighted": round(syn_weighted, 2), "hits": syn_hits[:10]},
            "inflation": {"weighted": round(infl_weighted, 2), "hits": infl_hits[:10]},
            "rhythm": rhythm_detail,
            "structure": struct_detail,
            "punctuation": punct_detail,
        },
        "focus": focus,
    }


# ---------------------------------------------------------------------------
# Integrity guard: protect numbers, citations, acronyms, quotes and user terms.
# ---------------------------------------------------------------------------

NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])\d+(?:[.,]\d+)*(?:[%％])?(?![A-Za-z0-9_])")
ACRONYM_RE = re.compile(r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]{1,}(?:[-/][A-Z0-9]+)*(?![A-Za-z0-9])")
QUOTE_RE = re.compile(r"“([^”\n]{1,240})”|\"([^\"\n]{1,240})\"|「([^」\n]{1,240})」|『([^』\n]{1,240})』")
CITATION_RES = [
    re.compile(r"\[\s*\d+(?:\s*[,;\-–—]\s*\d+)*\s*\]"),
    re.compile(r"\([^()\n]{0,100}(?:19|20)\d{2}[a-z]?(?:[^()\n]{0,40})?\)"),
    re.compile(r"（[^（）\n]{0,100}(?:19|20)\d{2}[a-z]?(?:[^（）\n]{0,40})?）"),
    re.compile(r"https?://[^\s，。；）)\]]+"),
    re.compile(r"\b10\.\d{4,9}/[^\s，。；）)\]]+"),
    re.compile(r"\bdoi:\s*[^\s，。；）)\]]+", re.IGNORECASE),
]


def extract_numbers(text: str) -> list[str]:
    return [m.group(0) for m in NUM_RE.finditer(text)]


def extract_citations(text: str) -> list[str]:
    found: list[str] = []
    for rx in CITATION_RES:
        for m in rx.finditer(text):
            found.append(re.sub(r"\s+", " ", m.group(0)).strip())
    return found


def extract_acronyms(text: str) -> list[str]:
    return [m.group(0) for m in ACRONYM_RE.finditer(text)]


def extract_quotes(text: str) -> list[str]:
    out: list[str] = []
    for m in QUOTE_RE.finditer(text):
        val = next((g for g in m.groups() if g is not None), "")
        if val:
            out.append(re.sub(r"\s+", " ", val).strip())
    return out


def compare_counter(before: list[str], after: list[str]) -> dict[str, Any]:
    cb = Counter(before)
    ca = Counter(after)
    missing = []
    added = []
    for key in sorted(set(cb) | set(ca)):
        diff = ca.get(key, 0) - cb.get(key, 0)
        if diff < 0:
            missing.append({"value": key, "missing": -diff})
        elif diff > 0:
            added.append({"value": key, "extra": diff})
    return {
        "before_count": len(before),
        "after_count": len(after),
        "missing": missing,
        "added": added,
    }


def split_terms(value: str | None) -> list[str]:
    if not value:
        return []
    parts = re.split(r"[\n;；]+", value)
    return [p.strip() for p in parts if p.strip()]


def read_protect_terms(value: str | None, file: str | None) -> list[str]:
    terms = split_terms(value)
    if file:
        p = Path(file)
        if p.exists():
            terms.extend(split_terms(p.read_text(encoding="utf-8-sig", errors="replace")))
    # Preserve order, drop exact duplicates.
    seen: set[str] = set()
    out: list[str] = []
    for t in terms:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def _fmt_items(items: list[dict[str, Any]], limit: int = 6) -> str:
    if not items:
        return ""
    chunks = []
    for it in items[:limit]:
        if "missing" in it:
            chunks.append(f"{it['value']}×{it['missing']}")
        else:
            chunks.append(f"{it['value']}×{it['extra']}")
    more = "" if len(items) <= limit else f" 等 {len(items)} 项"
    return "、".join(chunks) + more


def guard_texts(before: str, after: str, protected_terms: list[str] | None = None) -> dict[str, Any]:
    protected_terms = protected_terms or []
    failures: list[str] = []
    warnings: list[str] = []

    checks: dict[str, dict[str, Any]] = {}
    data = {
        "numbers": (extract_numbers(before), extract_numbers(after)),
        "citations": (extract_citations(before), extract_citations(after)),
        "acronyms": (extract_acronyms(before), extract_acronyms(after)),
        "quotes": (extract_quotes(before), extract_quotes(after)),
    }
    for name, (b, a) in data.items():
        cmp = compare_counter(b, a)
        checks[name] = cmp
        miss = _fmt_items(cmp["missing"])
        add = _fmt_items(cmp["added"])
        zh_name = {"numbers": "数字", "citations": "引文", "quotes": "引语", "acronyms": "缩写/术语"}[name]
        if name in {"numbers", "citations"}:
            if miss:
                failures.append(f"丢失{zh_name}: {miss}")
            if add:
                failures.append(f"新增{zh_name}: {add}")
        elif name == "quotes":
            if miss:
                failures.append(f"丢失{zh_name}: {miss}")
            if add:
                warnings.append(f"新增{zh_name}: {add}")
        elif name == "acronyms":
            if miss:
                warnings.append(f"{zh_name}出现次数减少: {miss}（若不是有意改写，请用 --protect 保护关键术语）")
            if add:
                warnings.append(f"新增{zh_name}: {add}")

    # User-protected strings
    terms_report: list[dict[str, Any]] = []
    missing_terms: list[str] = []
    for term in protected_terms:
        b = before.count(term)
        a = after.count(term)
        ok = a >= b
        terms_report.append({"term": term, "before": b, "after": a, "ok": ok})
        if not ok:
            missing_terms.append(f"{term}（{b}→{a}）")
    if missing_terms:
        failures.append("丢失受保护术语: " + "、".join(missing_terms[:8]))

    # Length ratio
    det_b = detect_language(before)
    det_a = detect_language(after)
    ub = max(1, det_b["cjk"] + det_b["latin_words"])
    ua = det_a["cjk"] + det_a["latin_words"]
    ratio = round(ua / ub, 3)
    if ub >= 20:
        if ratio < 0.50 or ratio > 1.80:
            failures.append(f"篇幅变化超出安全范围（改写后/原文={ratio:.2f}）")
        elif ratio < 0.75 or ratio > 1.35:
            warnings.append(f"篇幅变化较大（改写后/原文={ratio:.2f}），请检查是否删掉限定或漏改段落")

    # Language preservation (auto-detected)
    lang_b = det_b["lang"]
    lang_a = det_a["lang"]
    if det_b["cjk"] + det_b["latin_words"] >= 15 and det_a["cjk"] + det_a["latin_words"] >= 15:
        if lang_b != lang_a:
            failures.append(f"语言发生变化（{lang_b} → {lang_a}）")

    return {
        "ok": len(failures) == 0,
        "failures": failures,
        "warnings": warnings,
        "checks": checks,
        "protected_terms": terms_report,
        "length_ratio": ratio,
        "before_units": ub,
        "after_units": ua,
        "language_before": lang_b,
        "language_after": lang_a,
    }


# ---------------------------------------------------------------------------
# Reporting: Markdown card + optional self-contained HTML dashboard
# ---------------------------------------------------------------------------


def _bar(rate: float, width: int = 20) -> str:
    n = int(round(clamp(rate / 100.0) * width))
    return "█" * n + "░" * (width - n)


def _delta_sentence(before: float, after: float) -> tuple[str, str, float, float | None]:
    drop = before - after
    if abs(drop) < 0.05:
        return "持平", "0.0 个百分点", 0.0, 0.0 if before > 0 else None
    if drop > 0:
        direction = "↓"
        text = f"{drop:.1f} 个百分点"
    else:
        direction = "↑"
        text = f"{abs(drop):.1f} 个百分点（回退）"
    rel = (drop / before * 100.0) if before > 0 else None
    return direction, text, drop, rel


def _top_dim_changes(before: dict[str, Any], after: dict[str, Any], n: int = 3) -> list[str]:
    rows: list[tuple[float, str]] = []
    for k, meta in before["dimensions"].items():
        b = meta["score"]
        a = after["dimensions"][k]["score"]
        rows.append((b - a, f"{DIM_LABELS[k]} {b:.1f} → {a:.1f}"))
    rows.sort(key=lambda x: -x[0])
    out = [r[1] for r in rows if r[0] > 0.05][:n]
    return out


def guard_summary(guard: dict[str, Any]) -> str:
    c = guard["checks"]
    n = c["numbers"]
    ci = c["citations"]
    ac = c["acronyms"]
    q = c["quotes"]
    mark = "✅ 通过" if guard["ok"] else "❌ 未通过"
    return (
        f"{mark}（数字 {n['after_count']}/{n['before_count']} · 引文 {ci['after_count']}/{ci['before_count']} · "
        f"缩写/术语 {ac['after_count']}/{ac['before_count']} · 引语 {q['after_count']}/{q['before_count']}）"
    )


def focus_summary(before: dict[str, Any], after: dict[str, Any] | None = None) -> str:
    fb = before.get("focus") or {}
    if after is None:
        return (
            f"防御性叠用句 {fb.get('defensive_stack_sentences', 0)} · "
            f"空泛免责 / 套话 {fb.get('boilerplate_total', 0)} · "
            f"附加式过渡 {fb.get('additive_density_per_1000', 0.0):.1f}/千字"
        )
    fa = after.get("focus") or {}
    return (
        f"防御性叠用句 {fb.get('defensive_stack_sentences', 0)}→{fa.get('defensive_stack_sentences', 0)} · "
        f"空泛免责 / 套话 {fb.get('boilerplate_total', 0)}→{fa.get('boilerplate_total', 0)} · "
        f"附加式过渡 {fb.get('additive_density_per_1000', 0.0):.1f}→{fa.get('additive_density_per_1000', 0.0):.1f}/千字"
    )


def build_markdown(payload: dict[str, Any], include_details: bool = True) -> str:
    before = payload["before"]
    after = payload.get("after")
    guard = payload.get("guard")
    official = payload.get("official")
    lines: list[str] = []

    if after is None:
        lines.append("### AI 率看板 · 基线（本地代理，非官方检测）")
        lines.append("")
        lines.append(f"**基线 AI 痕迹代理率：{before['score']:.1f}%**")
        lines.append("")
        lines.append("```text")
        lines.append(f"改写前  {_bar(before['score'])}  {before['score']:.1f}%")
        lines.append("```")
        lines.append("")
        lines.append(
            f"- 语言：{'中文' if before['lang'] == 'zh' else 'English'} · 样本可信度：{before['confidence']} · "
            f"行文单元 {before['units']} · 句子 {before['metrics']['sentences']} · 段落 {before['metrics']['paragraphs']}"
        )
        top = sorted(before["dimensions"].values(), key=lambda x: -x["score"])[:3]
        lines.append("- 当前主要特征：" + "；".join(f"{d['label']} {d['score']:.1f}" for d in top))
        if before.get("focus"):
            lines.append("- 聚焦 / 反防御自检（advisory）：" + focus_summary(before))
            for adv in before["focus"].get("advisories", []):
                lines.append(f"  - ⚠️ {adv}")
        lines.append("- 说明：" + PROXY_NOTE)
        return "\n".join(lines)

    direction, delta_text, drop, rel = _delta_sentence(before["score"], after["score"])
    lines.append("### AI 率看板 · 本地代理（非官方检测）")
    lines.append("")
    head = f"**{before['score']:.1f}% → {after['score']:.1f}%**　**{direction} {delta_text}**"
    if rel is not None:
        if rel >= 0:
            head += f"　相对下降 **{rel:.1f}%**"
        else:
            head += f"　相对上升 **{abs(rel):.1f}%**"
    lines.append(head)
    lines.append("")
    lines.append("```text")
    lines.append(f"改写前  {_bar(before['score'])}  {before['score']:5.1f}%")
    lines.append(f"改写后  {_bar(after['score'])}  {after['score']:5.1f}%")
    lines.append("```")
    lines.append("")
    if after["score"] < before["score"]:
        lines.append("**结论：AI 痕迹代理率下降。**")
    elif after["score"] > before["score"]:
        lines.append("**结论：AI 痕迹代理率上升。请不要把这版当终稿，优先恢复过度改写处并重新复测。**")
    else:
        lines.append("**结论：AI 痕迹代理率基本持平。**")
    lines.append("")
    top = _top_dim_changes(before, after, 3)
    if top:
        lines.append("- 降幅最大：" + "；".join(top))
    else:
        lines.append("- 降幅最大：暂无显著下降维度")
    if guard:
        lines.append("- 完整性闸门：" + guard_summary(guard))
    summary_line = (
        f"- 语言：{'中文' if after['lang'] == 'zh' else 'English'}"
        + ("（中英混合）" if (before.get("mixed") or after.get("mixed")) else "")
        + f" · 样本可信度：{after['confidence']} · 改写后 {after['units']} 行文单元"
    )
    if guard:
        summary_line += f" · 篇幅变化 ×{guard['length_ratio']:.2f}"
    lines.append(summary_line)
    if before.get("focus") and after.get("focus"):
        lines.append("- 聚焦 / 反防御自检（advisory）：" + focus_summary(before, after))
        for adv in after["focus"].get("advisories", []):
            lines.append(f"  - ⚠️ 改写后仍提示：{adv}")
    if official:
        b = official.get("before")
        a = official.get("after")
        det = official.get("detector") or "外部检测器"
        if b is not None and a is not None:
            odrop = b - a
            mark = "↓" if odrop >= 0 else "↑"
            lines.append(f"- 平台复测（{det}，用户提供）：{b:.1f}% → {a:.1f}% · {mark} {abs(odrop):.1f} 个百分点")
        else:
            lines.append(f"- 平台复测（{det}，用户提供）：信息不完整，待补 before/after 两个百分数")
    else:
        lines.append("- 平台复测：未提供（本卡仅为本地代理分）")
    lines.append("- 说明：" + PROXY_NOTE)

    if not include_details:
        return "\n".join(lines)

    lines.append("")
    lines.append("#### 维度变化")
    lines.append("")
    lines.append("| 维度 | 改写前 | 改写后 | 变化 | 权重 |")
    lines.append("|---|---:|---:|---:|---:|")
    for k in WEIGHTS:
        b = before["dimensions"][k]["score"]
        a = after["dimensions"][k]["score"]
        diff = a - b
        arrow = "↓" if diff < 0 else ("↑" if diff > 0 else "→")
        lines.append(
            f"| {DIM_LABELS[k]} | {b:.1f} | {a:.1f} | {arrow} {abs(diff):.1f} | {WEIGHTS[k]*100:.0f}% |"
        )

    if guard:
        lines.append("")
        lines.append("#### 完整性与人工复核")
        lines.append("")
        if guard["ok"]:
            lines.append("- 自动闸门：✅ 通过。数字、引文、受保护术语均未丢失；引语未丢失。")
        else:
            lines.append("- 自动闸门：❌ 未通过。请先修复以下问题，再展示最终看板：")
            for f in guard["failures"]:
                lines.append(f"  - ❌ {f}")
        for w in guard["warnings"]:
            lines.append(f"  - ⚠️ {w}")
        terms = guard.get("protected_terms") or []
        if terms:
            lines.append("- 受保护术语：" + "；".join(f"{t['term']} {t['after']}/{t['before']}" for t in terms))
        lines.append("- 仍需人工逐字核对：研究结论的方向与强度、否定和条件、限定词、图表/公式编号、参考文献对应关系。")

    if before.get("focus") and after.get("focus"):
        lines.append("")
        lines.append("#### 聚焦 / 反防御自检（advisory，不计入代理率）")
        lines.append("")
        lines.append("- 指标：" + focus_summary(before, after))
        advisories = after["focus"].get("advisories", [])
        if advisories:
            for adv in advisories:
                lines.append(f"- ⚠️ 改写后仍提示：{adv}")
        else:
            lines.append("- 改写后未触发防御性叠用、空泛免责或附加式过渡阈值。")
        lines.append(
            "- 判断口径：必要的证据限定只保留一次并紧贴论断；真实局限与负结果必须保留。"
            "该自检只标记“叠用限定 / 套话式免责 / 附加式过渡过密”，不是官方检测，也不进入代理率加权。"
        )

    lines.append("")
    lines.append("#### 复算口径")
    lines.append("")
    lines.append(
        "代理率 = 模板词/套话 30% + AI 句式 20% + 句长节奏均匀度 15% + 段落/结构对称 15% + 标点过密 10% + 意义拔高 10%。"
        "分值越高，说明规则可识别的 AI 写作特征越密；它不能证明作者身份，也不能预测任一商业检测器的具体分数。"
    )
    return "\n".join(lines)


def _pct_width(rate: float) -> float:
    return round(clamp(rate / 100.0) * 100, 1)


def build_html(payload: dict[str, Any]) -> str:
    before = payload["before"]
    after = payload.get("after")
    guard = payload.get("guard")
    official = payload.get("official")
    generated = payload.get("generated_at", "")
    title = "AI 率下降看板" if after is not None else "AI 率基线看板"

    if after is not None:
        direction, delta_text, drop, rel = _delta_sentence(before["score"], after["score"])
        verdict = "代理 AI 痕迹率下降" if drop > 0 else ("代理 AI 痕迹率上升，建议回退过度改写" if drop < 0 else "代理 AI 痕迹率基本持平")
        delta_html = f"<span class='delta {'good' if drop > 0 else ('bad' if drop < 0 else 'flat')}'>{html.escape(direction)} {html.escape(delta_text)}</span>"
        rel_html = f"<span class='rel'>相对{'下降' if rel is not None and rel >= 0 else '上升'} {abs(rel):.1f}%</span>" if rel is not None else ""
        bars = f"""
        <div class="bar-row"><div class="bar-label">改写前</div><div class="track"><div class="fill before" style="width:{_pct_width(before['score'])}%"></div></div><div class="bar-value">{before['score']:.1f}%</div></div>
        <div class="bar-row"><div class="bar-label">改写后</div><div class="track"><div class="fill after" style="width:{_pct_width(after['score'])}%"></div></div><div class="bar-value">{after['score']:.1f}%</div></div>
        """
        hero_numbers = f"""
        <div class="hero-numbers">
          <div class="num-block"><span class="num-label">改写前</span><strong>{before['score']:.1f}<small>%</small></strong></div>
          <div class="arrow">→</div>
          <div class="num-block"><span class="num-label">改写后</span><strong class="after-num">{after['score']:.1f}<small>%</small></strong></div>
          <div class="delta-wrap">{delta_html}{rel_html}</div>
        </div>
        """
    else:
        verdict = "尚未提供改写后文本"
        bars = f"""
        <div class="bar-row"><div class="bar-label">基线</div><div class="track"><div class="fill before" style="width:{_pct_width(before['score'])}%"></div></div><div class="bar-value">{before['score']:.1f}%</div></div>
        """
        hero_numbers = f"""
        <div class="hero-numbers">
          <div class="num-block"><span class="num-label">基线 AI 痕迹代理率</span><strong>{before['score']:.1f}<small>%</small></strong></div>
        </div>
        """

    # Dimension rows
    dim_rows: list[str] = []
    for k in WEIGHTS:
        b = before["dimensions"][k]["score"]
        a = after["dimensions"][k]["score"] if after else None
        if after is not None:
            diff = a - b
            arrow = "↓" if diff < 0 else ("↑" if diff > 0 else "→")
            dim_rows.append(
                f"<tr><td class='dim-name'>{html.escape(DIM_LABELS[k])}<span class='weight'>权重 {WEIGHTS[k]*100:.0f}%</span></td>"
                f"<td data-label='改写前'><div class='mini-track'><div class='mini-fill before' style='width:{_pct_width(b)}%'></div></div><span>{b:.1f}</span></td>"
                f"<td data-label='改写后'><div class='mini-track'><div class='mini-fill after' style='width:{_pct_width(a)}%'></div></div><span>{a:.1f}</span></td>"
                f"<td data-label='变化' class='{'good' if diff < 0 else ('bad' if diff > 0 else 'flat')}'>{arrow} {abs(diff):.1f}</td></tr>"
            )
        else:
            dim_rows.append(
                f"<tr><td class='dim-name'>{html.escape(DIM_LABELS[k])}<span class='weight'>权重 {WEIGHTS[k]*100:.0f}%</span></td>"
                f"<td data-label='基线'><div class='mini-track'><div class='mini-fill before' style='width:{_pct_width(b)}%'></div></div><span>{b:.1f}</span></td></tr>"
            )

    # Guard block
    if guard:
        if guard["ok"]:
            guard_html = (
                f"<div class='gate ok'><span class='gate-icon'>✓</span><div><strong>完整性闸门通过</strong>"
                f"<p>{html.escape(guard_summary(guard))}</p></div></div>"
            )
        else:
            items = "".join(f"<li>{html.escape(f)}</li>" for f in guard["failures"])
            guard_html = (
                f"<div class='gate bad'><span class='gate-icon'>!</span><div><strong>完整性闸门未通过，先修复再当作终稿</strong>"
                f"<ul>{items}</ul></div></div>"
            )
        if guard["warnings"]:
            guard_html += "<ul class='warnings'>" + "".join(f"<li>{html.escape(w)}</li>" for w in guard["warnings"]) + "</ul>"
        c = guard["checks"]
        guard_metrics = f"""
        <div class="metric-grid">
          <div><span>数字</span><strong>{c['numbers']['after_count']} / {c['numbers']['before_count']}</strong></div>
          <div><span>引文</span><strong>{c['citations']['after_count']} / {c['citations']['before_count']}</strong></div>
          <div><span>缩写 / 术语</span><strong>{c['acronyms']['after_count']} / {c['acronyms']['before_count']}</strong></div>
          <div><span>引语</span><strong>{c['quotes']['after_count']} / {c['quotes']['before_count']}</strong></div>
          <div><span>篇幅变化</span><strong>×{guard['length_ratio']:.2f}</strong></div>
        </div>
        """
    else:
        guard_html = "<div class='gate neutral'><span class='gate-icon'>i</span><div><strong>尚未做完整性对比</strong><p>提供改写后文本后，才会检查数字、引文、缩写、引语和受保护术语。</p></div></div>"
        guard_metrics = ""

    # Focus / anti-defensive advisory block (non-scoring)
    focus_block = ""
    if before.get("focus") and after and after.get("focus"):
        fb = before["focus"]
        fa = after["focus"]
        focus_advis = ""
        if fa.get("advisories"):
            focus_advis = "<ul class='warnings'>" + "".join(
                f"<li>{html.escape(a)}</li>" for a in fa["advisories"]
            ) + "</ul>"
        focus_block = f"""
        <div class="focus-box">
          <h3>聚焦 / 反防御自检 <small>advisory · 不计入代理率</small></h3>
          <div class="focus-grid">
            <div><span>防御性叠用句</span><strong>{fb.get('defensive_stack_sentences', 0)} → {fa.get('defensive_stack_sentences', 0)}</strong></div>
            <div><span>空泛免责 / 套话</span><strong>{fb.get('boilerplate_total', 0)} → {fa.get('boilerplate_total', 0)}</strong></div>
            <div><span>附加式过渡 / 千字</span><strong>{fb.get('additive_density_per_1000', 0.0):.1f} → {fa.get('additive_density_per_1000', 0.0):.1f}</strong></div>
          </div>
          {focus_advis}
          <p class="focus-note">必要限定只保留一次并紧贴论断；真实局限、负结果与范围条件必须保留。</p>
        </div>
        """

    # Official block
    if official:
        det = html.escape(official.get("detector") or "外部检测器")
        ob, oa = official.get("before"), official.get("after")
        if ob is not None and oa is not None:
            od = ob - oa
            arrow = "↓" if od >= 0 else "↑"
            official_html = f"<div class='official'><span>平台复测 · {det}（用户提供）</span><strong>{ob:.1f}% → {oa:.1f}%</strong><em>{arrow} {abs(od):.1f} 个百分点</em></div>"
        else:
            official_html = f"<div class='official'><span>平台复测 · {det}（用户提供）</span><strong>信息不完整</strong></div>"
    else:
        official_html = "<div class='official muted'><span>平台复测</span><strong>未提供</strong><em>请以学校 / 期刊实际检测器为准</em></div>"

    lang_label = "中文" if before["lang"] == "zh" else "English"
    mixed_label = " · 中英混合" if (before.get("mixed") or (after and after.get("mixed"))) else ""
    after_dims_thead = "<th>改写前</th><th>改写后</th><th>变化</th>" if after else "<th>基线</th>"
    body_cols = 4 if after else 2
    dim_table = (
        f"<table class='dims'><thead><tr><th>维度</th>{after_dims_thead}</tr></thead><tbody>{''.join(dim_rows)}</tbody></table>"
    )
    note = PROXY_NOTE
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · 中英双轨论文降AIGC</title>
<style>
  :root {{ --paper:#f5f0e6; --ink:#211e19; --muted:#756a5c; --line:#d8cec0; --accent:#b5462a; --teal:#0d7768; --gold:#b58a32; --white:#fffdf8; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--paper); color:var(--ink); font-family:"Segoe UI","Microsoft YaHei",ui-sans-serif,sans-serif; line-height:1.55; }}
  .page {{ max-width:1040px; margin:0 auto; padding:40px 24px 56px; }}
  header {{ border-bottom:2px solid var(--ink); padding-bottom:18px; margin-bottom:24px; }}
  .eyebrow {{ font-size:12px; letter-spacing:.16em; text-transform:uppercase; color:var(--muted); font-weight:700; }}
  h1 {{ font-family:"Palatino Linotype","Noto Serif SC",Georgia,serif; font-size:clamp(34px,5vw,60px); line-height:1.05; margin:8px 0 8px; letter-spacing:-.02em; font-weight:700; }}
  .sub {{ display:flex; gap:10px 22px; flex-wrap:wrap; color:var(--muted); font-size:14px; }}
  .hero {{ background:var(--white); border:1px solid var(--line); border-radius:14px; padding:28px clamp(18px,4vw,40px); box-shadow:0 18px 44px rgba(44,35,21,.08); }}
  .hero-top {{ display:flex; justify-content:space-between; gap:16px; align-items:baseline; flex-wrap:wrap; }}
  .verdict {{ font-weight:700; font-size:15px; letter-spacing:.02em; }}
  .lang-tag {{ font-size:12px; color:var(--muted); border:1px solid var(--line); padding:3px 9px; border-radius:999px; }}
  .hero-numbers {{ display:flex; align-items:flex-end; gap:20px; flex-wrap:wrap; margin:22px 0 20px; }}
  .num-block {{ display:flex; flex-direction:column; gap:2px; }}
  .num-label {{ color:var(--muted); font-size:13px; font-weight:600; }}
  .num-block strong {{ font-family:"Palatino Linotype","Noto Serif SC",Georgia,serif; font-size:clamp(56px,11vw,104px); line-height:.95; letter-spacing:-.04em; font-weight:700; }}
  .num-block strong small {{ font-size:.36em; letter-spacing:0; margin-left:2px; font-family:"Segoe UI","Microsoft YaHei",sans-serif; font-weight:600; }}
  .after-num {{ color:var(--teal); }}
  .arrow {{ font-size:44px; color:var(--muted); padding-bottom:12px; font-family:Georgia,serif; }}
  .delta-wrap {{ display:flex; flex-direction:column; gap:9px; padding:0 0 8px 10px; margin-left:4px; border-left:1px solid var(--line); }}
  .delta {{ display:inline-block; font-weight:800; font-size:22px; color:var(--teal); }}
  .delta.bad {{ color:var(--accent); }} .delta.flat {{ color:var(--gold); }}
  .rel {{ font-size:13px; color:var(--muted); }}
  .bar-row {{ display:grid; grid-template-columns:76px 1fr 72px; gap:12px; align-items:center; margin:10px 0; }}
  .bar-label {{ color:var(--muted); font-size:13px; }}
  .track {{ height:18px; background:#e9e2d6; border-radius:3px; overflow:hidden; }}
  .fill {{ height:100%; border-radius:3px; }}
  .fill.before, .mini-fill.before {{ background:var(--accent); }}
  .fill.after, .mini-fill.after {{ background:var(--teal); }}
  .bar-value {{ text-align:right; font-variant-numeric:tabular-nums; font-weight:700; }}
  .layout {{ display:grid; grid-template-columns:minmax(0,1.4fr) minmax(260px,.8fr); gap:20px; margin-top:20px; align-items:start; }}
  .card {{ background:var(--white); border:1px solid var(--line); border-radius:12px; padding:22px; min-width:0; }}
  .card h2 {{ margin:0 0 14px; font-family:"Palatino Linotype","Noto Serif SC",Georgia,serif; font-size:21px; }}
  .dims {{ width:100%; border-collapse:collapse; font-size:14px; }}
  .dims th {{ text-align:left; font-size:12px; color:var(--muted); font-weight:700; padding:0 8px 8px; border-bottom:1px solid var(--line); }}
  .dims td {{ padding:10px 8px; border-bottom:1px solid #ebe4d9; vertical-align:middle; }}
  .dims tr:last-child td {{ border-bottom:0; }}
  .weight {{ display:block; font-size:11px; color:var(--muted); margin-top:2px; }}
  .dims td:nth-child(2), .dims td:nth-child(3) {{ min-width:92px; }}
  .dims td:nth-child(2) span, .dims td:nth-child(3) span {{ float:right; font-variant-numeric:tabular-nums; font-size:12px; color:var(--muted); }}
  .mini-track {{ display:inline-block; width:44px; height:7px; background:#e9e2d6; border-radius:2px; overflow:hidden; vertical-align:middle; margin-right:6px; }}
  .mini-fill {{ height:100%; }}
  .good {{ color:var(--teal); }} .bad {{ color:var(--accent); }} .flat {{ color:var(--gold); }}
  .gate {{ display:flex; gap:12px; align-items:flex-start; padding:13px 14px; border-radius:9px; border:1px solid var(--line); background:#faf6ee; }}
  .gate.ok {{ border-color:#b9d9d0; background:#eef8f4; }}
  .gate.bad {{ border-color:#e7b9ac; background:#fcf0eb; }}
  .gate-icon {{ flex:0 0 24px; width:24px; height:24px; border-radius:50%; display:grid; place-items:center; background:var(--ink); color:#fff; font-weight:800; font-size:13px; }}
  .gate.ok .gate-icon {{ background:var(--teal); }} .gate.bad .gate-icon {{ background:var(--accent); }}
  .gate strong {{ display:block; font-size:14px; }} .gate p {{ margin:3px 0 0; color:var(--muted); font-size:12px; }}
  .gate ul {{ margin:6px 0 0 18px; padding:0; font-size:12px; }} .warnings {{ color:#8b641f; font-size:12px; padding-left:18px; }}
  .metric-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(105px,1fr)); gap:8px; margin-top:12px; }}
  .metric-grid div {{ border:1px solid var(--line); border-radius:7px; padding:9px 10px; background:#fbf8f2; }}
  .metric-grid span {{ display:block; font-size:11px; color:var(--muted); }} .metric-grid strong {{ font-size:16px; }}
  .focus-box {{ margin-top:16px; border-top:1px solid var(--line); padding-top:14px; }}
  .focus-box h3 {{ margin:0 0 9px; font-size:14px; }}
  .focus-box h3 small {{ font-weight:500; color:var(--muted); font-size:11px; margin-left:4px; }}
  .focus-grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:6px; }}
  .focus-grid div {{ border:1px solid var(--line); border-radius:7px; padding:8px; background:#fbf8f2; }}
  .focus-grid span {{ display:block; font-size:10.5px; color:var(--muted); line-height:1.3; }}
  .focus-grid strong {{ font-size:15px; font-variant-numeric:tabular-nums; }}
  .focus-note {{ margin:9px 0 0; font-size:11px; color:var(--muted); line-height:1.45; }}
  .official {{ margin-top:14px; padding:14px 16px; border-left:4px solid var(--gold); background:#fbf6e9; display:flex; gap:8px 16px; flex-wrap:wrap; align-items:baseline; font-size:13px; }}
  .official span {{ color:var(--muted); }} .official strong {{ font-size:16px; }} .official em {{ font-style:normal; font-weight:700; }}
  .official.muted {{ border-left-color:var(--line); }}
  .foot {{ margin-top:24px; color:var(--muted); font-size:12px; display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; border-top:1px solid var(--line); padding-top:14px; }}
  .note {{ margin-top:18px; font-size:12px; color:var(--muted); }}
  @media (max-width:820px) {{ .layout {{ grid-template-columns:1fr; }} .hero {{ padding:22px 16px; }} .arrow {{ display:none; }} .delta-wrap {{ border-left:0; padding-left:0; margin-left:0; }} }}
  @media (max-width:620px) {{
    .page {{ padding:26px 16px 40px; }}
    .eyebrow {{ font-size:11px; letter-spacing:.1em; overflow-wrap:anywhere; }}
    .sub {{ font-size:12.5px; gap:6px 14px; }}
    .hero {{ padding:20px 16px; }}
    .hero-top {{ gap:8px; }}
    .hero-numbers {{ gap:10px; align-items:flex-end; margin:18px 0 16px; }}
    .num-block strong {{ font-size:52px; }}
    .delta-wrap {{ flex-basis:100%; flex-direction:row; flex-wrap:wrap; align-items:baseline; gap:8px 12px; border-left:0; padding:0; margin:2px 0 0; }}
    .delta {{ font-size:20px; }}
    .bar-row {{ grid-template-columns:56px 1fr 58px; gap:8px; }}
    .card {{ padding:16px; }}
    .dims thead {{ display:none; }}
    .dims, .dims tbody {{ display:block; width:100%; }}
    .dims tr {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:5px 10px; padding:11px 0; border-bottom:1px solid #ebe4d9; align-items:center; }}
    .dims tr:last-child {{ border-bottom:0; }}
    .dims td {{ display:block; border:0 !important; padding:0 !important; min-width:0 !important; font-variant-numeric:tabular-nums; }}
    .dims td.dim-name {{ grid-column:1 / -1; font-weight:600; }}
    .dims td[data-label]::before {{ content:attr(data-label); display:block; color:var(--muted); font-size:10px; line-height:1.2; }}
    .dims td span {{ float:none !important; display:block; font-size:13px !important; color:var(--ink) !important; }}
    .dims td .mini-track {{ display:none; }}
    .foot {{ flex-direction:column; }}
  }}
  @media print {{ body {{ background:#fff; }} .hero,.card {{ box-shadow:none; }} .page {{ max-width:none; padding:18px; }} }}
</style>
</head>
<body>
<div class="page">
  <header>
    <div class="eyebrow">中英双轨论文降AIGC · v{VERSION} · 本地代理报告</div>
    <h1>{html.escape(title)}</h1>
    <div class="sub"><span>本地代理，不是官方检测</span><span>语言：{html.escape(lang_label + mixed_label)}</span><span>样本可信度：{html.escape(before['confidence'])}</span><span>生成：{html.escape(generated)}</span></div>
  </header>
  <section class="hero">
    <div class="hero-top"><div class="verdict">{html.escape(verdict)}</div><div class="lang-tag">规则透明的确定性评分</div></div>
    {hero_numbers}
    {bars}
    {official_html}
  </section>
  <div class="layout">
    <section class="card">
      <h2>六个维度</h2>
      {dim_table}
    </section>
    <section class="card">
      <h2>完整性与复算</h2>
      {guard_html}
      {guard_metrics}
      {focus_block}
      <p class="note">人工仍须核对：研究结论方向与强度、否定和条件、限定词、图表 / 公式编号、参考文献对应关系。</p>
    </section>
  </div>
  <p class="note">{html.escape(note)}</p>
  <footer class="foot"><span>中英双轨论文降AIGC · 聚焦式论文改写 SKILL</span><span>复算：python scripts/rate_scan.py &lt;原文&gt; --after &lt;改写稿&gt;</span></footer>
</div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _validate_rate(name: str, value: float | None) -> float | None:
    if value is None:
        return None
    if not (0 <= value <= 100):
        raise argparse.ArgumentTypeError(f"{name} 必须在 0–100 之间")
    return float(value)


def build_payload(args: argparse.Namespace) -> tuple[dict[str, Any], str, str | None]:
    text_before = read_text_file(args.before)
    text_after = read_text_file(args.after) if args.after else None
    before = score_text(text_before, args.lang)
    after = score_text(text_after, args.lang) if text_after is not None else None
    terms = read_protect_terms(args.protect, args.protect_file)
    guard = guard_texts(text_before, text_after, terms) if text_after is not None else None

    official = None
    if args.official_before is not None or args.official_after is not None:
        official = {
            "detector": args.detector or "外部检测器",
            "before": _validate_rate("official-before", args.official_before),
            "after": _validate_rate("official-after", args.official_after),
        }
    payload: dict[str, Any] = {
        "version": VERSION,
        "generated_at": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"),
        "file_before": str(Path(args.before).resolve()),
        "file_after": str(Path(args.after).resolve()) if args.after else None,
        "lang_requested": args.lang,
        "before": before,
        "after": after,
        "guard": guard,
        "official": official,
    }
    if after is not None:
        drop = round(before["score"] - after["score"], 1)
        rel = round(drop / before["score"] * 100.0, 1) if before["score"] > 0 else None
        payload["comparison"] = {
            "drop_points": drop,
            "relative_drop_pct": rel,
            "improved": drop > 0.05,
            "guard_ok": bool(guard and guard["ok"]),
        }
    markdown = build_markdown(payload, include_details=True)
    return payload, markdown, build_html(payload) if after is not None else None


def write_optional(path: str | None, content: str) -> None:
    if not path:
        return
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="中英双轨论文降AIGC 本地 AI 痕迹代理评分 + 完整性闸门 + 前后看板（非官方检测器）"
    )
    ap.add_argument("before", help="改写前文件（.txt/.md/.docx）")
    ap.add_argument("--after", help="改写后文件（.txt/.md/.docx）；不提供则只输出基线")
    ap.add_argument("--lang", choices=["auto", "zh", "en"], default="auto", help="语言，默认自动识别")
    ap.add_argument("--protect", help="必须原样保留的术语，分号 / 换行分隔")
    ap.add_argument("--protect-file", help="受保护术语文件，一行一个")
    ap.add_argument("--official-before", type=float, help="外部检测器给出的改写前 AI 率 0–100")
    ap.add_argument("--official-after", type=float, help="外部检测器给出的改写后 AI 率 0–100")
    ap.add_argument("--detector", help="外部检测器名称，如 CNKI / 知网 / Turnitin / GPTZero")
    ap.add_argument("--out-json", help="写入 JSON 指标文件")
    ap.add_argument("--out-md", help="写入 Markdown 报告文件")
    ap.add_argument("--out-html", help="写入自包含 HTML 看板")
    ap.add_argument("--json", action="store_true", help="向标准输出打印 JSON 而不是 Markdown")
    ap.add_argument("--quiet", action="store_true", help="不向标准输出打印报告")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    # Windows pipes and legacy consoles often default to GBK. The report uses
    # block bars and Chinese punctuation, so force UTF-8 on the text streams.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    args = parse_args(argv)
    try:
        payload, markdown, html_report = build_payload(args)
    except (FileNotFoundError, ValueError, argparse.ArgumentTypeError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1

    stdout_text = json.dumps(payload, ensure_ascii=False, indent=2) if args.json else markdown
    if not args.quiet:
        print(stdout_text)
    write_optional(args.out_json, json.dumps(payload, ensure_ascii=False, indent=2))
    write_optional(args.out_md, markdown)
    if args.out_html:
        if html_report is None:
            print("提示: --out-html 需要同时提供 --after；已跳过 HTML。", file=sys.stderr)
        else:
            write_optional(args.out_html, html_report)

    if payload.get("guard") is not None and not payload["guard"]["ok"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
