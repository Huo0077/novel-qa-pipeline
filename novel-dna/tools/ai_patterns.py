#!/usr/bin/env python3
"""AI writing pattern library for Chinese web novels.

Seven categories of AI-flavored writing, each with regex patterns
and severity weights. Used by dna_detect.py for L1 detection.
"""
import re
from typing import Dict, List, Tuple

AI_PATTERNS: List[Tuple[re.Pattern, str, int]] = [
    # Category 1: Empty metaphors
    (re.compile(r"仿佛(一切|整个|某种|什么东西|所有)"), "空洞比喻", 1),
    (re.compile(r"犹如(神|魔|鬼|仙|梦境|幻影)(?!一般|般)"), "空洞比喻", 1),
    (re.compile(r"像(是某种|是什么|有一种).{1,20}(感觉|错觉|预感)"), "空洞比喻", 2),

    # Category 2: Over-summarization
    (re.compile(r"(或许|也许|大概|可能).{0,5}(这|那).{0,10}(就是|便是|才是).{0,10}(意义|真谛|真相|答案)"), "过度总结", 3),
    (re.compile(r"(他|她|叶凡|他们).{1,30}(终于|总算).{1,20}(明白|懂得|领悟|意识到)了"), "过度总结", 2),
    (re.compile(r"(人生|命运|天道|大道).{0,5}(就是|不过是|无非是)"), "过度总结", 3),

    # Category 3: Fixed exclamations
    (re.compile(r"(\w{1,2})！(这|那|竟然|居然|怎么)"), "固定感叹", 1),
    (re.compile(r"(天哪|天呐|老天|我的天)(?!的)"), "固定感叹", 1),
    (re.compile(r"(不可思议|难以置信|匪夷所思)(?!的)"), "固定感叹", 2),

    # Category 4: Hesitation patterns
    (re.compile(r"不知(为何|为什么|怎么|从何时).{1,20}(了|起来|开始)"), "犹豫句式", 1),
    (re.compile(r"莫名(其妙|地|的).{1,20}(感到|觉得|产生)"), "犹豫句式", 2),
    (re.compile(r"似乎.{1,20}(在|是|有|要|想|能)"), "犹豫句式", 1),

    # Category 5: Name avoidance
    (re.compile(r"(那个|那位|某个)(男子|女子|身影|人|存在)"), "回避命名", 2),
    (re.compile(r"(一道|一声|一阵).{1,10}(声音|气息|波动|力量)"), "回避命名", 1),

    # Category 6: Filler sentences
    (re.compile(r"(显然|毫无疑问|毋庸置疑|众所周知).{1,30}(。|！)"), "废话连篇", 2),
    (re.compile(r"(\w{2,4})心中(\w{1,3})想(着|到|起|要)"), "废话连篇", 1),

    # Category 7: Emotional overload
    (re.compile(r"心中(一震|一颤|一紧|一痛|一荡).{1,30}心中(一震|一颤|一紧|一痛|一荡)"), "情感过载", 3),
    (re.compile(r"(\w{1,3})中(闪过|涌起|升起|掠过).{1,20}(情绪|感觉|念头|想法)"), "情感过载", 1),
]


def detect_ai_patterns(text: str) -> List[Dict]:
    """Scan text and return all AI pattern matches with positions."""
    results = []
    for pattern, category, severity in AI_PATTERNS:
        for m in pattern.finditer(text):
            results.append({
                "category": category,
                "severity": severity,
                "match": m.group(),
                "start": m.start(),
                "end": m.end(),
                "context": text[max(0, m.start() - 20): m.end() + 20]
            })
    return results


def calculate_ai_score(matches: List[Dict], text_length: int) -> float:
    """Calculate normalized AI-flavor score (0-100)."""
    if text_length == 0:
        return 0.0
    weighted = sum(m["severity"] for m in matches)
    normalized = (weighted / text_length) * 10000
    return round(min(normalized, 100.0), 2)


if __name__ == "__main__":
    test_text = "叶凡仿佛看到了某种希望。他心中一震，似乎明白了什么。"
    matches = detect_ai_patterns(test_text)
    score = calculate_ai_score(matches, len(test_text))
    print(f"Matches: {len(matches)}, Score: {score}")
    for m in matches:
        print(f"  [{m['category']}] severity={m['severity']}: '{m['match']}'")
