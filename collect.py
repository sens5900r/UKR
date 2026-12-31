#!/usr/bin/env python3
"""Collect a daily Ukraine situation log.

The log keeps headlines, links, and figures attributed to the publisher.
Loss figures are the Ukrainian General Staff estimates relayed by Ukrinform.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from zoneinfo import ZoneInfo

SEOUL = ZoneInfo("Asia/Seoul")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

UKRINFORM_RSS = "https://www.ukrinform.net/rss/rubric-ato"
ARMYINFORM_RSS = "https://armyinform.com.ua/feed/"
BBC_UKRAINIAN_RSS = "https://www.bbc.com/ukrainian/index.xml"

KOREAN_FEEDS = [
    ("연합뉴스", "https://www.yna.co.kr/rss/international.xml"),
    ("연합뉴스", "https://www.yna.co.kr/rss/politics.xml"),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=07&plink=RSSREADER"),
    ("한겨레", "https://www.hani.co.kr/rss/international/"),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/?outputType=xml"),
    ("매일경제", "https://www.mk.co.kr/rss/30000001/"),
    ("JTBC", "https://fs.jtbc.co.kr/RSS/newsflash.xml"),
]

NAVER_QUERIES = ("우크라이나", "우크라")
NAVER_STARTS = (1, 11, 21, 31)

KO_MARKERS = (
    "우크라",
    "젤렌스키",
    "키이우",
    "키예프",
    "하르키우",
    "오데사",
    "자포리자",
    "헤르손",
    "도네츠크",
    "루한스크",
    "바흐무트",
    "크림반도",
    "드니프로",
    "미콜라이우",
    "포크로우스크",
    "쿠피얀스크",
    "총참모부",
    "돈바스",
)
KO_TITLE_CONTEXT = (
    "러시아",
    "러군",
    "푸틴",
    "드론",
    "미사일",
    "공습",
    "전쟁",
    "나토",
    "발트",
    "흑해",
    "지중해",
    "젤렌",
    "키이우",
    "자포리",
    "오데사",
    "하르키",
    "방공",
    "점령",
    "확전",
    "교전",
)

SITUATION_MARKERS = (
    "attack",
    "drone",
    "missile",
    "strike",
    "engagement",
    "axis",
    "casualt",
    "losses",
    "zelensky",
    "front line",
    "shell",
    "air defense",
    "air raid",
    "bridge",
    "killed",
    "україн",
    "injured",
    "offensive",
    "general staff",
    "nato",
    "guarantee",
    "glide bomb",
    "зіткнен",
    "атак",
    "удар",
    "обстріл",
    "дрон",
    "ракет",
    "ппо",
    "зеленськ",
    "втратами",
    "напрям",
    "штурм",
    "київ",
    "фронт",
    "окупант",
    "ворог",
    "генштаб",
    "зсу",
)

SID_SECTION = {
    "100": "정치-오피니언",
    "110": "정치-오피니언",
    "101": "경제",
    "102": "사회-생활문화-IT과학",
    "103": "사회-생활문화-IT과학",
    "105": "사회-생활문화-IT과학",
    "104": "세계",
}

PLACE_KO = {
    "Kostiantynivka": "코스탼티니우카",
    "Khmelnytskyi": "흐멜니츠키",
    "Dnipropetrovsk": "드니프로페트로우스크",
    "Zaporizhzhia": "자포리자",
    "Kremenchuk": "크레멘추크",
    "Zakarpattia": "자카르파탸",
    "Sloviansk": "슬로비얀스크",
    "Berdiansk": "베르단스크",
    "Mykolaiv": "미콜라이우",
    "Kharkiv": "하르키우",
    "Merefa": "메레파",
    "Kaniv": "카니우",
    "Kherson": "헤르손",
    "Kyiv": "키이우",
    "Rivne": "리우네",
    "Odesa": "오데사",
    "Sumy": "수미",
}
DISTRICTS = {
    "Shevchenkivskyi": "셰우첸키우스키",
    "Voznesenivskyi": "보즈네세니우스키",
}


AXIS_KO = {
    "Northern Slobozhanshchyna and Kursk": "북슬로보잔슈치나·쿠르스크",
    "Southern Slobozhanshchyna": "남슬로보잔슈치나",
    "Kupiansk": "쿠피얀스크",
    "Lyman": "리만",
    "Sloviansk": "슬로비얀스크",
    "Kramatorsk": "크라마토르스크",
    "Kostiantynivka": "코스탼티니우카",
    "Pokrovsk": "포크로우스크",
    "Huliaipole": "훌리아이폴레",
    "Oleksandrivka, Orikhiv, and Dnipro River": "올렉산드리우카·오리히우·드니프로",
    "Volyn and Polissia": "볼린·폴리샤",
}

MONTHS = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}
MONTH_KO = {name: f"{number}월" for name, number in MONTHS.items()}
WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
}
NUM = r"(\d[\d,]*|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"

TOPIC_ORDER = ("전선", "손실", "후방", "외교", "기타")
KOREAN_SECTION_ORDER = ("세계", "정치-오피니언", "경제", "사회-생활문화-IT과학")

NOTES = [
    "인명과 장비 수치는 우크라이나 총참모부 발표를 우크린포름이 전한 것입니다. 독립적으로 확인된 값이 아닙니다.",
    "총참모부 누리집(zsu.gov.ua)은 이 수집기가 직접 열지 못합니다. 축별 수치는 우크린포름 기사에서 집계했습니다.",
    "네이버 검색은 우크라이나와 먼 기사를 함께 보여 줍니다. 제목이나 요약에 우크라이나 관련 말이 있는 항목만 남겼습니다.",
    "우크라이나어 제목은 번역하지 않고 원문으로 두었습니다.",
]


def clean_text(value: str) -> str:
    text = re.sub(r"</?mark[^>]*>", "", value or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text).replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def to_int(token: str) -> int:
    token = token.replace(",", "").lower()
    if token.isdigit():
        return int(token)
    return WORDS[token]


def parse_datetime(value: str) -> datetime | None:
    text = (value or "").strip()
    if not text:
        return None
    parsed = None
    try:
        parsed = parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError):
        parsed = None
    if parsed is None:
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def relative_korean_time(label: str, now: datetime) -> datetime | None:
    match = re.search(r"(\d+)\s*분\s*전", label)
    if match:
        return now - timedelta(minutes=int(match.group(1)))
    match = re.search(r"(\d+)\s*시간\s*전", label)
    if match:
        return now - timedelta(hours=int(match.group(1)))
    match = re.search(r"(\d+)\s*일\s*전", label)
    if match:
        return now - timedelta(days=int(match.group(1)))
    return None


def within_window(moment: datetime | None, now: datetime, hours: int) -> bool:
    if moment is None:
        return False
    return moment >= now - timedelta(hours=hours)


def seoul_label(moment: datetime | None, fallback: str = "") -> str:
    if moment is None:
        return fallback
    return moment.astimezone(SEOUL).strftime("%m-%d %H:%M")


def mentions_ukraine(title: str, summary: str) -> bool:
    if any(marker in title for marker in KO_MARKERS):
        return True
    return any(marker in summary for marker in KO_MARKERS) and any(word in title for word in KO_TITLE_CONTEXT)


def is_situation(title: str, summary: str) -> bool:
    blob = f"{title} {summary}".lower()
    return any(marker in blob for marker in SITUATION_MARKERS)


def repair_url(url: str) -> str:
    url = (url or "").strip()
    doubled = re.match(r"https?://[^/\s]+(https?://\S+)$", url)
    if doubled:
        return doubled.group(1)
    return url


def canonical_url(url: str) -> str:
    url = repair_url(url)
    parts = urllib.parse.urlsplit(url)
    if not parts.scheme or not parts.netloc:
        return (url or "").strip()
    drop = {
        "nso",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "ref",
        "wlog_tag3",
        "inflow",
        "division",
        "plink",
        "oc",
        "at_medium",
        "at_campaign",
    }
    query = urllib.parse.parse_qsl(parts.query, keep_blank_values=False)
    kept = [(key, value) for key, value in query if key.lower() not in drop]
    return urllib.parse.urlunsplit(
        (parts.scheme, parts.netloc.lower(), parts.path, urllib.parse.urlencode(kept), "")
    )


def classify_topic(title: str, summary: str) -> str:
    blob = f"{title} {summary}".lower()
    if any(word in blob for word in ("casualt", "losses", "personnel")) or re.search(r"втрат(?!и)", blob):
        return "손실"
    if any(
        word in blob
        for word in (
            "drone",
            "missile",
            "air defense",
            "air raid",
            "bridge",
            "strike",
            "shell",
            "injured",
            "killed",
            "kyiv",
            "odesa",
            "izium",
            "дрон",
            "ракет",
            "ппо",
            "обстріл",
            "київ",
            "пожеж",
        )
    ):
        return "후방"
    if any(
        word in blob
        for word in (
            "engagement",
            "axis",
            "front",
            "assault",
            "offensive",
            "зіткнен",
            "напрям",
            "штурм",
            "фронт",
        )
    ):
        return "전선"
    if any(
        word in blob
        for word in ("zelensky", "зеленськ", "nato", "нато", "guarantee", "гарант", "summit", "talks")
    ):
        return "외교"
    return "기타"


def korean_section(url: str, title: str, summary: str) -> str:
    match = re.search(r"[?&]sid=(\d+)", url)
    if match and match.group(1) in SID_SECTION:
        return SID_SECTION[match.group(1)]
    blob = f"{title} {summary}"
    if any(word in blob for word in ("칼럼", "사설", "대통령", "국회", "여당", "야당", "외교부")):
        return "정치-오피니언"
    if any(word in blob for word in ("주가", "증시", "유가", "곡물", "방산", "국방비")):
        return "경제"
    return "세계"


def get(url: str, extra_headers: dict | None = None, timeout: int = 25) -> str:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/json,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko,en;q=0.8,uk;q=0.6",
    }
    if extra_headers:
        headers.update(extra_headers)
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
        charset = response.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, "replace").lstrip("\ufeff")


def parse_rss(xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text.lstrip("\ufeff"))
    items = []
    for node in root.findall(".//item"):
        published = node.findtext("pubDate") or node.findtext("{http://purl.org/dc/elements/1.1/}date") or ""
        items.append(
            {
                "title": clean_text(node.findtext("title") or ""),
                "url": repair_url(clean_text(node.findtext("link") or "")),
                "summary": clean_text(node.findtext("description") or ""),
                "published_dt": parse_datetime(published),
            }
        )
    return items


def parse_naver_html(html: str, now: datetime) -> list[dict]:
    parts = re.split(r'alt="([^"]+)의 프로필 이미지"', html)
    found = []
    for index in range(1, len(parts), 2):
        outlet = unescape(parts[index]).strip()
        chunk = parts[index + 1]
        title_match = re.search(r"type-headline1\">(.*?)</span>", chunk, re.S)
        if not title_match:
            continue
        href_match = re.search(r'href="([^"]+)"[^>]*data-heatmap-target="\.tit"', chunk)
        if not href_match:
            continue
        body_match = re.search(r"type-body1\">(.*?)</span>", chunk, re.S)
        time_match = re.search(r">(\d+\s*분\s*전|\d+\s*시간\s*전|\d+\s*일\s*전)<", chunk)
        label = re.sub(r"\s+", "", time_match.group(1)) if time_match else ""
        found.append(
            {
                "source": outlet,
                "title": clean_text(title_match.group(1)),
                "summary": clean_text(body_match.group(1)) if body_match else "",
                "url": unescape(href_match.group(1)),
                "published_dt": relative_korean_time(label, now) if label else None,
                "published_label": "",
                "language": "ko",
                "origin": "naver",
            }
        )
    return found


def naver_more_url(query: str, start: int) -> str:
    params = {
        "query": query,
        "start": str(start),
        "sort": "1",
        "pd": "4",
        "nso": "so:dd,p:1d,a:all",
        "ssc": "tab.news.all",
        "sm": "tab_smr",
        "photo": "0",
        "field": "0",
        "office_section_code": "0",
        "office_type": "0",
        "mynews": "0",
    }
    return "https://s.search.naver.com/p/newssearch/4/api/tab/more?" + urllib.parse.urlencode(params)


def paragraphs_from_html(html: str) -> list[str]:
    paragraphs = []
    for raw in re.findall(r"<p[^>]*>(.*?)</p>", html, re.S):
        text = clean_text(raw)
        if len(text) < 40 or text.startswith("Read also"):
            continue
        if "While citing and using" in text or text.startswith("©") or text.startswith("Online media"):
            continue
        paragraphs.append(text)
    return paragraphs


def _axis_kind(rest: str) -> tuple[int | None, str]:
    if re.search(r"no assault|no signs", rest, re.I):
        return 0, "none"
    recorded = re.search(rf"recorded {NUM} Russian attacks?\b", rest, re.I)
    if recorded:
        return to_int(recorded.group(1)), "ground"
    repelled = re.search(rf"repelled {NUM} Russian attacks?\b", rest, re.I)
    if repelled:
        return to_int(repelled.group(1)), "ground"
    if re.search(r"airstrikes?\b", rest, re.I):
        air = re.search(rf"launched {NUM} airstrikes?\b", rest, re.I)
        if air:
            return to_int(air.group(1)), "air"
    launched = re.search(rf"launched {NUM} attacks?\b", rest, re.I)
    if launched:
        return to_int(launched.group(1)), "ground"
    return None, "other"


def normalize_axis_name(name: str) -> str:
    name = re.sub(r"\s+,", ",", name)
    return re.sub(r"\s+", " ", name).strip()


def axis_line(name: str, rest: str, attacks: int | None, kind: str) -> str:
    label = AXIS_KO.get(name, name)
    if kind == "none":
        return f"{label} 축은 지상 공격이 없었습니다."
    if kind == "ground" and attacks is not None:
        return f"{label} 축에서 러시아군 공격 {attacks}회가 기록됐습니다."
    if kind == "air" and attacks is not None:
        shelling = re.search(rf"{NUM} shelling", rest, re.I)
        extra = f", 포격 {to_int(shelling.group(1))}회" if shelling else ""
        return f"{label} 축에서 항공 타격 {attacks}회{extra}가 기록됐습니다."
    return f"{label} 축 소식이 있습니다."


def parse_war_update(paragraphs: list[str]) -> dict:
    facts: dict = {"axes": [], "axis_lines": []}
    for paragraph in paragraphs:
        as_of = re.search(
            r"as of (\d+)\s*([ap])\.m\. on ([A-Za-z]+) (\d+)",
            paragraph,
            re.I,
        )
        if as_of and as_of.group(3) in MONTHS:
            hour = int(as_of.group(1))
            meridian = as_of.group(2).lower()
            if meridian == "p" and hour != 12:
                hour += 12
            if meridian == "a" and hour == 12:
                hour = 0
            facts["as_of_label"] = f"{MONTHS[as_of.group(3)]}월 {as_of.group(4)}일 {hour:02d}:00"

        airstrikes = re.search(rf"launched {NUM} airstrikes, dropping {NUM} guided", paragraph, re.I)
        if airstrikes:
            facts["airstrikes"] = to_int(airstrikes.group(1))
            facts["glide_bombs"] = to_int(airstrikes.group(2))
        drones = re.search(rf"deployed {NUM} attack drones", paragraph, re.I)
        if drones:
            facts["attack_drones"] = to_int(drones.group(1))
        shelling = re.search(
            rf"carried out {NUM} shelling attacks, including {NUM} using multiple-launch",
            paragraph,
            re.I,
        )
        if shelling:
            facts["shelling"] = to_int(shelling.group(1))
            facts["mlrs"] = to_int(shelling.group(2))

        axis = re.match(r"(.+?)\s+ax(?:is|es):\s+(.+)$", paragraph)
        if not axis:
            continue
        name = normalize_axis_name(axis.group(1))
        rest = axis.group(2).strip()
        attacks, kind = _axis_kind(rest)
        facts["axes"].append({"name": name, "attacks": attacks, "kind": kind})
        facts["axis_lines"].append(axis_line(name, rest, attacks, kind))
    return facts


def _matched_number(match: re.Match | None) -> int:
    if not match:
        return 0
    for group in match.groups():
        if group:
            return to_int(group)
    return 0


def extract_city_hit(title: str) -> dict | None:
    if re.search(r"kills man, injures two|killing a man and injuring two", title, re.I):
        return None
    if re.search(r"\b(?:One|Civilian) killed, another injured\b", title):
        killed, injured = 1, 1
    else:
        killed_match = re.search(rf"\b(?:(?:killed|kills|killing|kill) {NUM}|{NUM} killed)\b", title, re.I)
        injured_match = re.search(rf"\b(?:injured|injures|injuring|injure) {NUM}\b", title, re.I)
        killed = _matched_number(killed_match)
        injured = _matched_number(injured_match)
    if not killed and not injured:
        return None
    if re.search(r"Kyiv,\s*Kaniv", title):
        label = "키이우와 카니우"
    else:
        primary = ""
        earliest = len(title) + 1
        for name, korean in PLACE_KO.items():
            match = re.search(rf"\b{re.escape(name)}\b", title)
            if match and match.start() < earliest:
                earliest = match.start()
                primary = korean
        if not primary:
            return None
        label = primary
        for name, korean in DISTRICTS.items():
            if re.search(rf"\b{name}\b", title):
                label = f"{label} {korean}"
                break
    if not injured and re.search(r"another injured|injuring another", title, re.I):
        injured = 1
    children_match = re.search(rf"including {NUM} child", title, re.I)
    children = to_int(children_match.group(1)) if children_match else 0
    if re.search(r"\binfant\b", title, re.I):
        children = max(children, 1)
        if re.search(r"adults and infant", title, re.I):
            injured += 1
    if re.search(r"\bshelling\b", title, re.I):
        cause = "포격으로 "
    elif re.search(r"\bdrone\b", title, re.I):
        cause = "드론 공격으로 "
    elif re.search(r"\bmissile\b", title, re.I):
        cause = "미사일 공격으로 "
    elif re.search(r"\bresidential\b", title, re.I):
        cause = "주거지 공격으로 "
    else:
        cause = ""
    via = "젤렌스키를 인용해 " if re.search(r"\bZelensky\b", title) else ""
    return {
        "label": label,
        "killed": killed,
        "injured": injured,
        "children": children,
        "cause": cause,
        "via": via,
    }


def prune_city_hits(hits: list[dict]) -> list[dict]:
    kept: list[dict] = []
    for hit in hits:
        dominated = any(
            other["label"] == hit["label"]
            and other["killed"] >= hit["killed"]
            and other["injured"] >= hit["injured"]
            and (other["killed"] > hit["killed"] or other["injured"] > hit["injured"])
            for other in hits
        )
        duplicate = any(
            earlier["label"] == hit["label"]
            and earlier["killed"] == hit["killed"]
            and earlier["injured"] == hit["injured"]
            for earlier in kept
        )
        if not dominated and not duplicate:
            kept.append(hit)
    kept.sort(key=lambda item: (item["killed"], item["injured"]), reverse=True)
    return kept


def absorb_item_facts(facts: dict, items: list[dict]) -> None:
    hits: list[dict] = []
    for item in items:
        blob = f"{item['title']} {item['summary']}"
        engagements = re.search(r"(\d[\d,]*) combat engagements", blob, re.I)
        if engagements and "engagements" not in facts:
            facts["engagements"] = to_int(engagements.group(1))
        day = re.search(r"up by ([\d,]+) over past day", blob, re.I)
        if day:
            facts["personnel_day"] = to_int(day.group(1))
        month = re.search(
            r"([\d,]+) personnel casualties in (?:the war against Ukraine|Ukraine war) in ([A-Za-z]+)",
            blob,
            re.I,
        )
        if month and month.group(2) in MONTH_KO:
            facts["personnel_month"] = to_int(month.group(1))
            facts["month_ko"] = MONTH_KO[month.group(2)]
        drones = re.search(r"(?:down|neutralized) (\d+) of (?:the )?(\d+) (?:Russian )?drones", blob, re.I)
        if drones:
            facts["drones_downed"] = int(drones.group(1))
            facts["drones_launched"] = int(drones.group(2))
        izium = re.search(r"on Izium rises to (\d+)", blob, re.I)
        if not izium and "Izium" in blob:
            izium = re.search(r"(\d+) people, including a child, were injured", blob, re.I)
        if izium:
            facts["izium_injured"] = int(izium.group(1))
        if re.search(r"homes were damaged in a Russian attack on Odesa|damages three homes in Odesa", blob, re.I):
            facts["odesa_homes"] = True
        if re.search(r"closes all bridges", blob, re.I):
            facts["kyiv_bridges"] = True
        if re.search(r"security guarantee", blob, re.I):
            facts["security_guarantees"] = True
        if re.search(r"ракетний удар по Києву|missile strike on Kyiv|strikes could come", blob, re.I):
            facts["strike_warning"] = True
        if "Гуляйпол" in blob and "дві роти" in blob:
            facts["huliaipole_companies"] = True
        if re.search(r"атакував Київ|attacks Kyiv", blob, re.I):
            facts["kyiv_hit"] = True
        if "Zaporizhzhia" in blob and re.search(r"kills man, injures two|killing a man and injuring two", blob, re.I):
            facts["zaporizhzhia_apartment"] = True
        hit = extract_city_hit(item["title"])
        if hit:
            hits.append(hit)
        barrage = re.search(rf"downs {NUM} Russian cruise missiles and {NUM} drones", blob, re.I)
        if barrage:
            facts["cruise_downed"] = to_int(barrage.group(1))
            facts["drones_neutralized"] = to_int(barrage.group(2))
        if "Kaniv" in blob and re.search(r"across (?:the )?dam|dam halted", blob, re.I):
            facts["kaniv_dam"] = True
        regions = re.search(r"hit (\d+) regions", blob, re.I)
        if regions:
            facts["regions_hit"] = int(regions.group(1))
        if re.search(r"fiercest fighting in Kostiantynivka|Kostiantynivka sector sees fiercest", item["title"], re.I):
            facts["fiercest_axis"] = "코스탼티니우카"
        if "Berdiansk" in item["title"] and "Rubicon" in item["title"]:
            facts["berdiansk_rubicon"] = True
        total = re.search(r"approximately ([\d,]+) personnel as of", blob, re.I)
        if total:
            facts["personnel_total"] = to_int(total.group(1))
        if "60만" in item["title"] and ("MI6" in blob or "해외정보국" in blob):
            facts["mi6"] = True
            facts["mi6_named"] = "메트러웰리" in blob
            facts["mi6_total"] = "160만" in blob
            facts["mi6_month"] = "5만" in blob
        if "녹취록" in item["title"]:
            facts["fake_transcript"] = True
        if "핵시설" in item["title"]:
            facts["nuclear_blame"] = True
    facts["city_hits"] = prune_city_hits(hits)


def heaviest_ground_axis(facts: dict) -> dict | None:
    ground = [
        axis
        for axis in facts.get("axes", [])
        if axis.get("kind") == "ground" and isinstance(axis.get("attacks"), int)
    ]
    if not ground:
        return None
    chosen = max(ground, key=lambda axis: axis["attacks"])
    return {"ko": AXIS_KO.get(chosen["name"], chosen["name"]), "attacks": chosen["attacks"]}


def build_points(facts: dict) -> list[str]:
    points = []
    if facts.get("engagements"):
        when = f"({facts['as_of_label']} 키이우)" if facts.get("as_of_label") else ""
        sentence = f"우크린포름이 전한 총참모부 집계{when}로 지난 하루 교전은 {facts['engagements']:,}회입니다."
        heavy = heaviest_ground_axis(facts)
        if heavy:
            sentence += f" 지상 공격이 가장 많이 기록된 축은 {heavy['ko']}({heavy['attacks']}회)입니다."
        elif facts.get("fiercest_axis"):
            sentence += f" 교전이 가장 거셌던 구간은 {facts['fiercest_axis']}입니다."
        points.append(sentence)
    if all(key in facts for key in ("airstrikes", "glide_bombs", "attack_drones", "shelling")):
        mlrs = f"(다연장 {facts['mlrs']}회)" if facts.get("mlrs") is not None else ""
        points.append(
            "같은 집계에서 항공 타격 "
            f"{facts['airstrikes']:,}회, 유도폭탄 {facts['glide_bombs']:,}발, "
            f"자폭 드론 {facts['attack_drones']:,}대, 포격 {facts['shelling']:,}회{mlrs}입니다."
        )
    if facts.get("personnel_day"):
        month = ""
        if facts.get("personnel_month") and facts.get("month_ko"):
            month = f" {facts['month_ko']} 한 달 인원 손실은 {facts['personnel_month']:,}명으로 집계됐습니다."
        total = ""
        if facts.get("personnel_total"):
            total = f" 같은 발표의 개전 이후 누적은 약 {facts['personnel_total']:,}명입니다."
        points.append(
            f"총참모부는 하루 러시아군 인원 손실을 {facts['personnel_day']:,}명으로 발표했습니다.{month}{total} "
            "이 수치는 총참모부 추정치입니다."
        )
    if facts.get("drones_downed") and facts.get("drones_launched"):
        points.append(
            f"우크라이나 방공군은 드론 {facts['drones_launched']}대 가운데 {facts['drones_downed']}대를 격추했다고 밝혔습니다."
        )
    if facts.get("cruise_downed") and facts.get("drones_neutralized"):
        points.append(
            "우크린포름은 순항미사일 "
            f"{facts['cruise_downed']}발과 드론 {facts['drones_neutralized']}대를 무력화했다고 전했습니다. "
            "이 대수는 발사 대수와 다른 집계입니다."
        )
    if facts.get("regions_hit"):
        points.append(
            f"코레츠키 총리는 밤사이 공격 피해가 {facts['regions_hit']}개 주에 있다고 우크린포름이 전했습니다."
        )
    if facts.get("kaniv_dam"):
        points.append("우크린포름은 카니우 미사일 공격으로 댐 통행이 멈췄고, 중요 시설 화재는 진화됐다고 전했습니다.")
    for hit in facts.get("city_hits") or []:
        parts = []
        if hit["killed"]:
            parts.append(f"사망 {hit['killed']}명")
        if hit["injured"]:
            injured = f"부상 {hit['injured']}명"
            if hit["children"]:
                injured += f"(어린이 {hit['children']}명)"
            parts.append(injured)
        points.append(
            f"우크린포름은 {hit.get('via', '')}{hit['label']}에서 {hit.get('cause', '')}{', '.join(parts)}이라고 전했습니다."
        )
    if facts.get("berdiansk_rubicon"):
        points.append("우크라이나군이 점령지 베르단스크의 러시아 루비콘 부대 거점을 때렸다고 우크린포름이 전했습니다.")
    if facts.get("kyiv_bridges"):
        points.append("키이우는 공습경보로 시내 다리를 일시 통제했습니다.")
    kyiv_already = any(hit["label"].startswith("키이우") for hit in facts.get("city_hits") or [])
    if facts.get("kyiv_hit") and not kyiv_already:
        points.append("키이우가 공격받았고, 우크라이나 구조대가 피해를 수습하고 있습니다.")
    if facts.get("izium_injured"):
        points.append(
            f"하르키우주 이지움 유도폭탄 공격으로 부상자 {facts['izium_injured']}명(어린이 포함)이 보도됐습니다."
        )
    if facts.get("odesa_homes"):
        points.append("오데사에서 러시아군 공격으로 주택이 파손되고 불이 났습니다.")
    if facts.get("zaporizhzhia_apartment"):
        points.append("자포리자 아파트 공격으로 남성 1명이 숨지고 여성 2명이 다쳤습니다.")
    if facts.get("strike_warning"):
        points.append("젤렌스키는 키이우를 포함한 도시에 러시아 미사일 공격 가능성을 경고했습니다.")
    if facts.get("security_guarantees"):
        points.append("젤렌스키는 안보 보장을 논의하기 위해 미국과 고위급 회동을 준비 중이라고 밝혔습니다.")
    if facts.get("huliaipole_companies"):
        points.append("아르미야인포름은 훌리아이폴레 인근에서 러시아 공격 부대 두 개 중대를 저지했다고 전했습니다.")
    if facts.get("mi6"):
        speaker = "블레이즈 메트러웰리 MI6 국장" if facts.get("mi6_named") else "MI6 국장"
        if facts.get("mi6_total") and facts.get("mi6_month"):
            spoken = "러시아군 사망자가 60만 명을 넘었고, 사상자는 160만 명 이상이며, 매달 약 5만 명이라고"
        elif facts.get("mi6_total"):
            spoken = "러시아군 사망자가 60만 명을 넘었고 사상자는 160만 명 이상이라고"
        elif facts.get("mi6_month"):
            spoken = "러시아군 사망자가 60만 명을 넘었고 매달 약 5만 명이라고"
        else:
            spoken = "러시아군 사망자가 60만 명을 넘었다고"
        points.append(
            f"뉴시스는 {speaker}이 {spoken} 말했다고 전했습니다. 총참모부 인원 손실 집계와 다른 기준입니다."
        )
    if facts.get("fake_transcript"):
        points.append(
            "한국 언론은 영국과 프랑스 정상이 전쟁을 2029년까지 끌자는 대화를 했다는 녹취록을, 음성도 없고 근거가 약한 문건으로 전했습니다."
        )
    if facts.get("nuclear_blame"):
        points.append(
            "뉴스1은 우크라이나 대통령실이 러시아의 핵시설 폭발 연루 의혹을 공격 확대의 명분으로 볼 수 있다고 했다고 전했습니다."
        )
    return points


def _item(
    *,
    source: str,
    title: str,
    url: str,
    summary: str,
    published_dt: datetime | None,
    language: str,
    origin: str,
    section: str,
    published_label: str = "",
) -> dict:
    return {
        "source": source,
        "title": title,
        "url": url,
        "summary": summary,
        "published_dt": published_dt,
        "published_label": published_label or seoul_label(published_dt),
        "language": language,
        "origin": origin,
        "section": section,
    }


def _title_key(title: str) -> str:
    return re.sub(r"\W+", "", title.casefold(), flags=re.UNICODE)


def _add(items: list[dict], seen: set, item: dict) -> None:
    key = canonical_url(item["url"]) or f"{item['source']}:{item['title']}"
    title_key = _title_key(item["title"])
    source_key = (item["source"], title_key)
    if not item["title"] or key in seen or (len(title_key) >= 12 and source_key in seen):
        return
    seen.add(key)
    if len(title_key) >= 12:
        seen.add(source_key)
    items.append(item)


def fetch_naver(fetch, now: datetime, hours: int, errors: list[dict]) -> list[dict]:
    found = []
    seen: set[str] = set()
    for query in NAVER_QUERIES:
        page_signatures: list[tuple[str, ...]] = []
        for start in NAVER_STARTS:
            url = naver_more_url(query, start)
            try:
                payload = json.loads(fetch(url, {"Referer": "https://search.naver.com/"}, 25))
                html = payload["collection"][0]["html"]
            except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError, TypeError) as exc:
                errors.append({"source": "naver", "message": f"{query} start={start}: {exc}"})
                break
            page = parse_naver_html(html, now)
            signature = tuple(canonical_url(entry["url"]) for entry in page)
            if not page or signature in page_signatures:
                break
            page_signatures.append(signature)
            for entry in page:
                if not mentions_ukraine(entry["title"], entry["summary"]):
                    continue
                if entry["published_dt"] is not None and not within_window(entry["published_dt"], now, hours):
                    continue
                entry["section"] = korean_section(entry["url"], entry["title"], entry["summary"])
                if not entry["published_label"]:
                    entry["published_label"] = seoul_label(entry["published_dt"])
                _add(found, seen, entry)
    return found


def fetch_feed_items(
    fetch,
    url: str,
    source: str,
    now: datetime,
    hours: int,
    errors: list[dict],
    predicate,
) -> list[dict]:
    try:
        entries = parse_rss(fetch(url))
    except (urllib.error.URLError, TimeoutError, ET.ParseError) as exc:
        errors.append({"source": source, "message": str(exc)})
        return []
    kept = []
    for entry in entries:
        if not within_window(entry["published_dt"], now, hours):
            continue
        if not predicate(entry["title"], entry["summary"]):
            continue
        kept.append(
            _item(
                source=source,
                title=entry["title"],
                url=entry["url"],
                summary=entry["summary"],
                published_dt=entry["published_dt"],
                language="ko" if source in {name for name, _ in KOREAN_FEEDS} else "en",
                origin=url,
                section=classify_topic(entry["title"], entry["summary"]),
            )
        )
    return kept


def fetch_war_update(fetch, items: list[dict], errors: list[dict]) -> dict:
    target = next((item for item in items if "combat engagements" in item["title"].lower()), None)
    facts = {"axes": [], "axis_lines": []}
    if target is None:
        return facts
    candidates = [target["url"]]
    if not target["url"].endswith(".html"):
        candidates.append(target["url"] + ".html")
    html = None
    last_error = None
    for url in candidates:
        try:
            html = fetch(url)
            break
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
    if html is None:
        errors.append({"source": "ukrinform-article", "message": str(last_error)})
        return facts
    return parse_war_update(paragraphs_from_html(html))


def collect(now: datetime | None = None, fetch=get, hours: int = 36) -> dict:
    now = now or datetime.now(SEOUL)
    if now.tzinfo is None:
        now = now.replace(tzinfo=SEOUL)
    errors: list[dict] = []
    seen: set[str] = set()
    items: list[dict] = []

    for entry in fetch_feed_items(fetch, UKRINFORM_RSS, "우크린포름", now, hours, errors, is_situation):
        entry["language"] = "en"
        _add(items, seen, entry)
    for entry in fetch_feed_items(fetch, ARMYINFORM_RSS, "아르미야인포름", now, hours, errors, is_situation):
        entry["language"] = "uk"
        _add(items, seen, entry)
    for entry in fetch_feed_items(fetch, BBC_UKRAINIAN_RSS, "BBC 우크라이나", now, hours, errors, is_situation):
        entry["language"] = "uk"
        _add(items, seen, entry)
    for source, url in KOREAN_FEEDS:
        for entry in fetch_feed_items(fetch, url, source, now, hours, errors, mentions_ukraine):
            entry["language"] = "ko"
            entry["section"] = korean_section(entry["url"], entry["title"], entry["summary"])
            _add(items, seen, entry)
    for entry in fetch_naver(fetch, now, hours, errors):
        _add(items, seen, entry)

    facts = fetch_war_update(fetch, items, errors)
    absorb_item_facts(facts, items)
    points = build_points(facts)
    items.sort(key=lambda item: item["published_dt"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)

    coverage = now.astimezone(SEOUL).date().isoformat()
    return {
        "coverage_date": coverage,
        "collected_at": now.astimezone(SEOUL).isoformat(timespec="minutes"),
        "window_hours": hours,
        "points": points,
        "axis_lines": facts.get("axis_lines", []),
        "items": [_export_item(item) for item in items],
        "errors": errors,
        "notes": NOTES,
    }


def _export_item(item: dict) -> dict:
    published = item.get("published_dt")
    summary = item["summary"]
    if len(summary) > 180:
        summary = summary[:179].rstrip() + "…"
    return {
        "published": published.isoformat() if published else "",
        "published_label": item.get("published_label") or "",
        "source": item["source"],
        "section": item["section"],
        "language": item["language"],
        "title": item["title"],
        "summary": summary,
        "url": item["url"],
        "origin": item["origin"],
    }


def _esc(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _md_link(title: str, url: str) -> str:
    safe = title.replace("[", "［").replace("]", "］")
    return f"[{safe}]({url})" if url else safe


def merge_x(report: dict, sidecar: dict) -> dict:
    merged = dict(report)
    merged["x_note"] = sidecar.get("note") or ""
    merged["x_lead"] = sidecar.get("lead") or ""
    merged["x_countries"] = list(sidecar.get("countries") or [])
    merged["x_points"] = list(sidecar.get("points") or [])
    merged["x_posts"] = list(sidecar.get("posts") or [])
    merged["x_stories"] = list(sidecar.get("stories") or [])
    if merged["x_note"]:
        notes = list(merged.get("notes") or [])
        if merged["x_note"] not in notes:
            notes.insert(0, merged["x_note"])
        merged["notes"] = notes
    return merged


def _country_markdown(report: dict) -> list[str]:
    countries = report.get("x_countries") or []
    if not countries and not report.get("x_lead"):
        return []
    lines = ["## 여러 나라 종합", ""]
    if report.get("x_lead"):
        lines.extend([report["x_lead"], ""])
    for country in countries:
        lines.extend([f"### {country['name']}", ""])
        lines.extend(f"- {point}" for point in country.get("points") or [])
        lines.append("")
    return lines


def _country_html(report: dict) -> str:
    countries = report.get("x_countries") or []
    if not countries and not report.get("x_lead"):
        return ""
    lead = f"<p>{_esc(report['x_lead'])}</p>" if report.get("x_lead") else ""
    blocks = []
    for country in countries:
        items = "".join(f"<li>{_esc(point)}</li>" for point in country.get("points") or [])
        blocks.append(f"<h3>{_esc(country['name'])}</h3><ul>{items}</ul>")
    return f"<h2>여러 나라 종합</h2>{lead}{''.join(blocks)}"


def _x_markdown(report: dict) -> list[str]:
    points = report.get("x_points") or []
    posts = report.get("x_posts") or []
    stories = report.get("x_stories") or []
    if not points and not posts and not stories:
        return []
    lines = ["## X에서 본 동향", ""]
    lines.extend(f"- {point}" for point in points)
    if points:
        lines.append("")
    if posts:
        lines.append("계정 게시물입니다.")
        lines.append("")
        for post in posts:
            when = post.get("published_label") or "시각 미상"
            lines.append(f"- {when} · {post['source']} · {_md_link(post['text'], post['url'])}")
        lines.append("")
    if stories:
        lines.extend(
            [
                "### X 뉴스 묶음",
                "",
                "여러 게시물을 X가 묶은 요약입니다. 계정 게시물과 어긋나면 계정 게시물을 기준으로 봅니다.",
                "",
            ]
        )
        for story in stories:
            when = story.get("published_label") or ""
            prefix = f"{when} · " if when else ""
            lines.append(f"- {prefix}{_md_link(story['name'], story['url'])}")
            if story.get("summary"):
                lines.append(f"  - {story['summary']}")
        lines.append("")
    return lines


def _x_html(report: dict) -> str:
    points = report.get("x_points") or []
    posts = report.get("x_posts") or []
    stories = report.get("x_stories") or []
    if not points and not posts and not stories:
        return ""
    point_html = "".join(f"<li>{_esc(point)}</li>" for point in points)
    post_html = ""
    if posts:
        rows = []
        for post in posts:
            when = _esc(post.get("published_label") or "시각 미상")
            rows.append(
                "<article>"
                f'<p class="src">{when} · {_esc(post["source"])}</p>'
                f'<p class="title"><a href="{_esc(post["url"])}">{_esc(post["text"])}</a></p>'
                "</article>"
            )
        post_html = "<h3>계정 게시물</h3>" + "".join(rows)
    story_html = ""
    if stories:
        rows = []
        for story in stories:
            when = story.get("published_label") or ""
            prefix = f"{_esc(when)} · " if when else ""
            summary = f'<p class="summary">{_esc(story["summary"])}</p>' if story.get("summary") else ""
            rows.append(
                "<article>"
                f'<p class="title">{prefix}<a href="{_esc(story["url"])}">{_esc(story["name"])}</a></p>'
                f"{summary}</article>"
            )
        story_html = (
            "<h3>X 뉴스 묶음</h3>"
            "<p class=\"meta\">여러 게시물을 X가 묶은 요약입니다. 계정 게시물과 어긋나면 계정 게시물을 기준으로 봅니다.</p>"
            + "".join(rows)
        )
    return f"<h2>X에서 본 동향</h2><ul>{point_html}</ul>{post_html}{story_html}"


def render_markdown(report: dict) -> str:
    source_line = f"수집 시각: {report['collected_at']} (한국시간). 최근 {report['window_hours']}시간과 네이버 뉴스의 최근 1일을 모았습니다."
    if report.get("x_countries"):
        source_line += " 앞부분은 여러 나라 발표를 출처별로 정리한 것이고, 이어서 X 계정 게시물입니다."
    elif report.get("x_posts"):
        source_line += " 앞부분은 같은 기간의 X 계정 게시물입니다."
    summary_heading = "통신 집계" if report.get("x_points") else "오늘 요지"
    lines = [
        f"# 우크라이나 동향 {report['coverage_date']}",
        "",
        source_line,
        "",
    ]
    lines.extend(_country_markdown(report))
    lines.extend(_x_markdown(report))
    lines.extend([f"## {summary_heading}", ""])
    if report["points"]:
        lines.extend(f"- {point}" for point in report["points"])
    else:
        lines.append("- 숫자로 묶을 전황 발표를 이번 수집에서 찾지 못했습니다. 아래 목록을 봐 주세요.")
    lines.append("")
    if report["axis_lines"]:
        lines.extend(["## 축별 기록", ""])
        lines.extend(f"- {line}" for line in report["axis_lines"])
        lines.append("")

    foreign = [item for item in report["items"] if item["language"] != "ko"]
    korean = [item for item in report["items"] if item["language"] == "ko"]
    lines.extend(["## 현지·국제 보도", ""])
    lines.extend(_markdown_groups(foreign, TOPIC_ORDER))
    lines.extend(["## 한국 언론", ""])
    if korean:
        lines.append(f"우크라이나가 드러난 한국 기사 {len(korean)}건입니다.")
        lines.append("")
    lines.extend(_markdown_groups(korean, KOREAN_SECTION_ORDER))
    lines.extend(["## 읽는 법", ""])
    lines.extend(f"- {note}" for note in report["notes"])
    if report["errors"]:
        lines.extend(["", "## 가져오지 못한 출처", ""])
        lines.extend(f"- {error['source']}: {error['message']}" for error in report["errors"])
    lines.append("")
    return "\n".join(lines)


def _markdown_groups(items: list[dict], order: tuple[str, ...]) -> list[str]:
    lines = []
    for section in order:
        grouped = [item for item in items if item["section"] == section]
        if not grouped:
            continue
        lines.extend([f"### {section}", ""])
        for item in grouped:
            when = item["published_label"] or "시각 미상"
            lines.append(f"- {when} · {item['source']} · {_md_link(item['title'], item['url'])}")
            if item["summary"] and item["summary"] != item["title"]:
                lines.append(f"  - {item['summary']}")
        lines.append("")
    if not lines:
        return ["이번 창에서 해당하는 항목이 없습니다.", ""]
    return lines


def render_html(report: dict) -> str:
    points = "".join(f"<li>{_esc(point)}</li>" for point in report["points"]) or "<li>숫자로 묶을 전황 발표를 이번 수집에서 찾지 못했습니다.</li>"
    summary_heading = "통신 집계" if report.get("x_points") else "오늘 요지"
    source_line = f"수집 시각 {_esc(report['collected_at'])} (한국시간). 최근 {report['window_hours']}시간과 네이버 뉴스의 최근 1일입니다."
    if report.get("x_countries"):
        source_line += " 앞부분은 여러 나라 발표를 출처별로 정리한 것이고, 이어서 X 계정 게시물입니다."
    elif report.get("x_posts"):
        source_line += " 앞부분은 같은 기간의 X 계정 게시물입니다."
    axes = "".join(f"<li>{_esc(line)}</li>" for line in report["axis_lines"])
    axis_block = f"<h2>축별 기록</h2><ul>{axes}</ul>" if axes else ""
    foreign = [item for item in report["items"] if item["language"] != "ko"]
    korean = [item for item in report["items"] if item["language"] == "ko"]
    notes = "".join(f"<li>{_esc(note)}</li>" for note in report["notes"])
    errors = "".join(f"<li>{_esc(error['source'])}: {_esc(error['message'])}</li>" for error in report["errors"])
    error_block = f"<h2>가져오지 못한 출처</h2><ul>{errors}</ul>" if errors else ""
    korean_lead = f"<p>우크라이나가 드러난 한국 기사 {len(korean)}건입니다.</p>" if korean else ""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>우크라이나 동향 {_esc(report['coverage_date'])}</title>
<style>
  body {{ margin: 0; background: #f6f3ee; color: #1e1a16; font-family: "Noto Sans KR", "Noto Sans CJK KR", "Apple SD Gothic Neo", sans-serif; line-height: 1.6; }}
  main {{ max-width: 820px; margin: 0 auto; padding: 40px 20px 80px; }}
  h1 {{ font-size: 1.8rem; letter-spacing: -0.03em; margin-bottom: 0.3rem; }}
  a {{ color: #1e1a16; }}
  .meta, .src {{ color: #5e564c; }}
  h2 {{ font-size: 1.15rem; margin-top: 2.2rem; border-top: 1px solid #e0d8cc; padding-top: 1rem; }}
  h3 {{ font-size: 1rem; margin-bottom: 0.2rem; }}
  article {{ padding: 0.75rem 0; border-bottom: 1px solid #ece6dc; }}
  .summary {{ margin: 0.2rem 0 0; color: #3f3933; }}
  .title {{ font-weight: 650; margin: 0.15rem 0; }}
  footer {{ margin-top: 2rem; color: #5e564c; font-size: 0.92rem; }}
</style>
</head>
<body>
<main>
<p class="meta"><a href="../index.html">날짜 목록</a></p>
<h1>우크라이나 동향 {_esc(report['coverage_date'])}</h1>
<p class="meta">{source_line}</p>
{_country_html(report)}
{_x_html(report)}
<h2>{summary_heading}</h2>
<ul>{points}</ul>
{axis_block}
<h2>현지·국제 보도</h2>
{_html_groups(foreign, TOPIC_ORDER)}
<h2>한국 언론</h2>
{korean_lead}
{_html_groups(korean, KOREAN_SECTION_ORDER)}
<footer>
<h2>읽는 법</h2>
<ul>{notes}</ul>
{error_block}
</footer>
</main>
</body>
</html>
"""


def _html_groups(items: list[dict], order: tuple[str, ...]) -> str:
    blocks = []
    for section in order:
        grouped = [item for item in items if item["section"] == section]
        if not grouped:
            continue
        articles = []
        for item in grouped:
            summary = ""
            if item["summary"] and item["summary"] != item["title"]:
                summary = f'<p class="summary">{_esc(item["summary"])}</p>'
            href = f'<a href="{_esc(item["url"])}">{_esc(item["title"])}</a>' if item["url"] else _esc(item["title"])
            articles.append(
                "<article>"
                f'<p class="src">{_esc(item["published_label"] or "시각 미상")} · {_esc(item["source"])}</p>'
                f'<p class="title">{href}</p>{summary}</article>'
            )
        blocks.append(f"<h3>{_esc(section)}</h3>{''.join(articles)}")
    if not blocks:
        return "<p>이번 창에서 해당하는 항목이 없습니다.</p>"
    return "".join(blocks)


def render_index(reports: list[dict]) -> str:
    rows = []
    for report in reports:
        x_points = report.get("x_points") or []
        lead = report.get("x_lead") or (x_points[0] if x_points else (report["points"][0] if report["points"] else "요지로 묶은 문장이 없습니다."))
        rows.append(
            "<li>"
            f'<a href="briefings/{_esc(report["coverage_date"])}.html">{_esc(report["coverage_date"])}</a>'
            f' <span class="meta">{_esc(report["collected_at"])}</span>'
            f"<p>{_esc(lead)}</p></li>"
        )
    archive = (
        "<li><a href=\"UKR_news1_230212.html\">2023-02-12 스냅샷</a></li>"
        "<li><a href=\"UKR_news1_today.html\">2023-02-16 스냅샷</a></li>"
        "<li><a href=\"UKR_news1.html\">2023-03-24 스냅샷</a></li>"
    )
    body = "".join(rows) or "<li>아직 일일 기록이 없습니다.</li>"
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>우크라이나 동향</title>
<style>
  body {{ margin: 0; background: #f6f3ee; color: #1e1a16; font-family: "Noto Sans KR", "Noto Sans CJK KR", "Apple SD Gothic Neo", sans-serif; line-height: 1.6; }}
  main {{ max-width: 820px; margin: 0 auto; padding: 40px 20px 80px; }}
  a {{ color: #1e1a16; }}
  .meta {{ color: #5e564c; }}
  li {{ margin: 1rem 0; }}
</style>
</head>
<body>
<main>
<h1>우크라이나 동향</h1>
<p class="meta">X 계정 게시물, 전황, 한국 언론 제목을 모읍니다. 시각은 한국시간입니다.</p>
<h2>일일 기록</h2>
<ul>{body}</ul>
<h2>2023년 스냅샷</h2>
<ul>{archive}</ul>
</main>
</body>
</html>
"""


def write_report(report: dict, root: Path) -> None:
    daily = root / "data" / "daily"
    briefings = root / "briefings"
    daily.mkdir(parents=True, exist_ok=True)
    briefings.mkdir(parents=True, exist_ok=True)
    date = report["coverage_date"]
    sidecar_path = root / "data" / "x" / f"{date}.json"
    if sidecar_path.exists():
        report = merge_x(report, json.loads(sidecar_path.read_text(encoding="utf-8")))
    (daily / f"{date}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (daily / f"{date}.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["published", "published_label", "source", "section", "language", "title", "summary", "url", "origin"],
        )
        writer.writeheader()
        writer.writerows(report["items"])
    (briefings / f"{date}.md").write_text(render_markdown(report), encoding="utf-8")
    (briefings / f"{date}.html").write_text(render_html(report), encoding="utf-8")
    reports = []
    for path in sorted(daily.glob("*.json"), reverse=True):
        reports.append(json.loads(path.read_text(encoding="utf-8")))
    (root / "index.html").write_text(render_index(reports), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="우크라이나 일일 동향을 수집합니다.")
    parser.add_argument("--hours", type=int, default=36, help="RSS에서 남길 최근 시간")
    args = parser.parse_args()
    report = collect(hours=args.hours)
    write_report(report, Path(__file__).resolve().parent)
    print(
        f"{report['coverage_date']} items={len(report['items'])} "
        f"points={len(report['points'])} errors={len(report['errors'])}"
    )


if __name__ == "__main__":
    main()
