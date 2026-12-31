import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import collect

NOW = datetime(2026, 12, 1, 17, 40, tzinfo=ZoneInfo("Asia/Seoul"))

NAVER_HTML = """
<img alt="뉴시스의 프로필 이미지">
<span>3분 전</span>
<a href="https://www.newsis.com/view/1?sid=104&amp;ref=naver" data-heatmap-target=".tit">
<span class="sds-comps-text-type-headline1">&quot;러 화물선, 우크라이나 연루 가능성&quot;</span></a>
<span class="sds-comps-text-type-body1">이집트 해역에서 <mark>우크라이나</mark> 연루 여부가 주목됩니다.</span>
<img alt="토큰포스트의 프로필 이미지">
<span>8분 전</span>
<a href="https://www.tokenpost.kr/news/1" data-heatmap-target=".tit">
<span class="sds-comps-text-type-headline1">스페인 우파 연정 가시화</span></a>
<span class="sds-comps-text-type-body1">이민과 안보 정책 변화 예고</span>
"""

WAR_HTML = """
<p>Ukrinform reports, citing a Facebook post by the General Staff of the Armed Forces of Ukraine on the battlefield situation as of 8 a.m. on December 1.</p>
<p>Russian forces launched 57 airstrikes, dropping 177 guided glide bombs. They also deployed 8,069 attack drones and carried out 1,928 shelling attacks, including 37 using multiple-launch rocket systems (MLRS).</p>
<p>Northern Slobozhanshchyna and Kursk axes: Russian forces launched three airstrikes using six guided glide bombs and carried out 33 shelling attacks, including two with MLRS.</p>
<p>Lyman axis: Russian troops launched four attacks toward Lyman.</p>
<p>Kramatorsk axis: Russian forces conducted no assault operations.</p>
<p>Kostiantynivka axis: Ukrainian forces recorded 12 Russian attacks.</p>
<p>Read also: something else that should be ignored.</p>
<p>While citing and using any materials on the Internet, links to the website ukrinform.net are mandatory.</p>
"""

UKR_RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel>
<item>
  <title>War update: 100 combat engagements on front line, most on Kostiantynivka axis</title>
  <link>https://www.ukrinform.net/rubric-ato/1-war-update.html</link>
  <description>Ukrainian forces reported 100 combat engagements.</description>
  <pubDate>Tue, 01 Dec 2026 10:05:00 +0200</pubDate>
</item>
<item>
  <title>Russia’s war casualty toll in Ukraine up by 2,031 over past day</title>
  <link>https://www.ukrinform.net/rubric-ato/2-losses.html</link>
  <description>Estimated losses rose.</description>
  <pubDate>Tue, 01 Dec 2026 08:07:00 +0200</pubDate>
</item>
<item>
  <title>Russia suffers record 68,104 personnel casualties in Ukraine war in November – General Staff</title>
  <link>https://www.ukrinform.net/rubric-ato/3-month.html</link>
  <description>Russian forces suffered an estimated 68,104 personnel casualties in the war against Ukraine in November.</description>
  <pubDate>Tue, 01 Dec 2026 09:21:00 +0200</pubDate>
</item>
<item>
  <title>Air defense forces down 76 of 105 Russian drones launched at Ukraine overnight</title>
  <link>https://www.ukrinform.net/rubric-ato/4-drones.html</link>
  <description>Ukraine’s air defense forces neutralized 76 of the 105 drones.</description>
  <pubDate>Tue, 01 Dec 2026 08:42:00 +0200</pubDate>
</item>
<item>
  <title>Kyiv temporarily closes all bridges</title>
  <link>https://www.ukrinform.net/rubric-ato/5-bridges.html</link>
  <description>Kyiv has temporarily closed all bridges.</description>
  <pubDate>Tue, 01 Dec 2026 09:49:00 +0200</pubDate>
</item>
<item>
  <title>Injury toll in Russian guided bomb attack on Izium rises to 15</title>
  <link>https://www.ukrinform.net/rubric-ato/6-izium.html</link>
  <description>At least 15 people, including a child, were injured.</description>
  <pubDate>Tue, 01 Dec 2026 09:33:00 +0200</pubDate>
</item>
<item>
  <title>Russian attack damages three homes in Odesa, sparks fire</title>
  <link>https://www.ukrinform.net/rubric-ato/7-odesa.html</link>
  <description>Three private homes were damaged in a Russian attack on Odesa.</description>
  <pubDate>Tue, 01 Dec 2026 08:25:00 +0200</pubDate>
</item>
<item>
  <title>Russian strike on Zaporizhzhia apartment building kills man, injures two women</title>
  <link>https://www.ukrinform.net/rubric-ato/11-zap.html</link>
  <description>A residential building in Zaporizhzhia was partially destroyed, killing a man and injuring two women.</description>
  <pubDate>Tue, 01 Dec 2026 06:20:00 +0200</pubDate>
</item>
<item>
  <title>Zelensky: Ukraine and U.S. preparing high-level meeting on security guarantees</title>
  <link>https://www.ukrinform.net/rubric-ato/8-talks.html</link>
  <description>The meeting will cover security guarantees and peace.</description>
  <pubDate>Tue, 01 Dec 2026 08:00:00 +0200</pubDate>
</item>
<item>
  <title>Major General Viktor Nazarov interview</title>
  <link>https://www.ukrinform.net/rubric-ato/9-interview.html</link>
  <description>A bad decision is better than no decision at all.</description>
  <pubDate>Tue, 01 Dec 2026 09:10:00 +0200</pubDate>
</item>
<item>
  <title>Old front-line engagement report</title>
  <link>https://www.ukrinform.net/rubric-ato/10-old.html</link>
  <description>100 combat engagements last month.</description>
  <pubDate>Tue, 01 Nov 2026 10:00:00 +0200</pubDate>
</item>
</channel></rss>
"""

ARMY_RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel>
<item>
  <title>поблизу Гуляйполя дві роти ворожих штурмовиків</title>
  <link>https://armyinform.com.ua/huliaipole</link>
  <description>Дві роти зупинили поблизу Гуляйполя.</description>
  <pubDate>Tue, 01 Dec 2026 08:03:03 +0000</pubDate>
</item>
<item>
  <title>Ворог вранці атакував Київ</title>
  <link>https://armyinform.com.ua/kyiv</link>
  <description>Рятувальники ліквідовують наслідки.</description>
  <pubDate>Tue, 01 Dec 2026 07:45:06 +0000</pubDate>
</item>
<item>
  <title>Пам’яті Данила Єфименка</title>
  <link>https://armyinform.com.ua/memory</link>
  <description>Народився та мешкав у селищі.</description>
  <pubDate>Tue, 01 Dec 2026 07:00:44 +0000</pubDate>
</item>
</channel></rss>
"""

YNA_RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel>
<item>
  <title>대통령, 우크라이나 지원 언급</title>
  <link>https://www.yna.co.kr/view/AKR1?sid=100</link>
  <description>국회에서 우크라이나 지원을 말했다.</description>
  <pubDate>Tue, 01 Dec 2026 08:00:00 +0900</pubDate>
</item>
<item>
  <title>개그맨 별세</title>
  <link>https://www.yna.co.kr/view/AKR2</link>
  <description>문화계 부고.</description>
  <pubDate>Tue, 01 Dec 2026 08:10:00 +0900</pubDate>
</item>
</channel></rss>
"""

EMPTY_RSS = """<?xml version="1.0"?><rss version="2.0"><channel></channel></rss>"""


def fake_fetch(url, extra_headers=None, timeout=25):
    if "newssearch" in url:
        return json.dumps({"collection": [{"html": NAVER_HTML}]})
    if url == collect.UKRINFORM_RSS:
        return UKR_RSS
    if "war-update" in url:
        return WAR_HTML
    if url == collect.ARMYINFORM_RSS:
        return ARMY_RSS
    if "yna.co.kr/rss/international" in url:
        return YNA_RSS
    return EMPTY_RSS


class CollectTest(unittest.TestCase):
    def test_naver_keeps_ukraine_items_only(self):
        items = collect.parse_naver_html(NAVER_HTML, NOW)
        self.assertEqual(len(items), 2)
        kept = [item for item in items if collect.mentions_ukraine(item["title"], item["summary"])]
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["source"], "뉴시스")
        self.assertEqual(kept[0]["published_dt"], NOW.replace(minute=37))
        self.assertNotIn("ref=naver", collect.canonical_url(kept[0]["url"]))

    def test_war_update_axes_use_words_and_digits(self):
        facts = collect.parse_war_update(collect.paragraphs_from_html(WAR_HTML))
        self.assertEqual(facts["as_of_label"], "12월 1일 08:00")
        self.assertEqual(facts["airstrikes"], 57)
        self.assertEqual(facts["attack_drones"], 8069)
        self.assertEqual(facts["shelling"], 1928)
        self.assertEqual(facts["mlrs"], 37)
        by_name = {axis["name"]: axis for axis in facts["axes"]}
        self.assertEqual(by_name["Lyman"]["attacks"], 4)
        self.assertEqual(by_name["Kostiantynivka"]["attacks"], 12)
        self.assertEqual(by_name["Kramatorsk"]["attacks"], 0)
        self.assertEqual(by_name["Northern Slobozhanshchyna and Kursk"]["kind"], "air")
        self.assertIn("리만 축에서 러시아군 공격 4회", " ".join(facts["axis_lines"]))

    def test_pipeline_builds_korean_points_and_drops_noise(self):
        report = collect.collect(now=NOW, fetch=fake_fetch, hours=36)
        titles = [item["title"] for item in report["items"]]
        self.assertIn("War update: 100 combat engagements on front line, most on Kostiantynivka axis", titles)
        self.assertNotIn("Major General Viktor Nazarov interview", titles)
        self.assertNotIn("Old front-line engagement report", titles)
        self.assertNotIn("Пам’яті Данила Єфименка", titles)
        self.assertNotIn("스페인 우파 연정 가시화", titles)
        self.assertNotIn("개그맨 별세", titles)
        text = "\n".join(report["points"])
        self.assertIn("교전은 100회", text)
        self.assertIn("코스탼티니우카(12회)", text)
        self.assertIn("8,069대", text)
        self.assertIn("2,031명", text)
        self.assertIn("11월 한 달 인원 손실은 68,104명", text)
        self.assertIn("76대", text)
        self.assertIn("다리를 일시 통제", text)
        self.assertIn("이지움", text)
        self.assertIn("오데사", text)
        self.assertIn("자포리자 아파트", text)
        self.assertIn("안보 보장", text)
        self.assertIn("두 개 중대", text)
        self.assertIn("키이우가 공격받았고", text)
        korean = next(item for item in report["items"] if item["source"] == "연합뉴스")
        self.assertEqual(korean["section"], "정치-오피니언")
        self.assertNotIn("<", report["points"][0])

    def test_passing_mentions_and_loss_words(self):
        self.assertFalse(collect.mentions_ukraine("물값 현실화", "우크라이나 전쟁으로 에너지 가격이 올랐다"))
        self.assertTrue(collect.mentions_ukraine("러 화물선 드론 공격", "우크라이나 연루 가능성"))
        self.assertNotEqual(collect.classify_topic("вибори", "партія втратить владу"), "손실")
        self.assertEqual(collect.classify_topic("місяць", "68 104 втратами російської армії"), "손실")
        facts = collect.parse_war_update(
            [
                "Oleksandrivka , Orikhiv , and Dnipro River axes: Russian forces conducted no assault operations."
            ]
        )
        self.assertEqual(
            facts["axis_lines"],
            ["올렉산드리우카·오리히우·드니프로 축은 지상 공격이 없었습니다."],
        )

    def test_city_hits_keep_separate_places_and_higher_tolls(self):
        titles = [
            "Zelensky: Four killed in Russian attacks on Kyiv, Kaniv",
            "Russian strike on Kremenchuk kills two, injures 12",
            "Russian drone strikes roadway in Kremenchuk, killing one, injuring three",
            "Russian forces strike residential area in Zaporizhzhia, killing three",
            "Russian shelling of Zaporizhzhia injures five, including two children",
            "Russian drone strike on Merefa in Kharkiv region kills two civilians, injures two others",
            "Civilian killed, another injured in Russian attack on Rivne",
            "Russian strike on Zaporizhzhia apartment building kills man, injures two women",
        ]
        hits = collect.prune_city_hits([hit for title in titles if (hit := collect.extract_city_hit(title))])
        labels = {(hit["label"], hit["killed"], hit["injured"], hit["children"]) for hit in hits}
        self.assertIn(("키이우와 카니우", 4, 0, 0), labels)
        self.assertIn(("크레멘추크", 2, 12, 0), labels)
        self.assertNotIn(("크레멘추크", 1, 3, 0), labels)
        self.assertIn(("자포리자", 3, 0, 0), labels)
        self.assertIn(("자포리자", 0, 5, 2), labels)
        zap = next(hit for hit in hits if hit["label"] == "자포리자" and hit["injured"] == 5)
        self.assertEqual(zap["cause"], "포격으로 ")
        kyiv = next(hit for hit in hits if hit["label"] == "키이우와 카니우")
        self.assertEqual(kyiv["via"], "젤렌스키를 인용해 ")
        self.assertIn(("메레파", 2, 2, 0), labels)
        self.assertIn(("리우네", 1, 1, 0), labels)
        self.assertFalse(any(hit["label"] == "자포리자" and hit["injured"] == 2 and hit["killed"] == 0 for hit in hits))
        facts = {
            "cruise_downed": 25,
            "drones_neutralized": 92,
            "kaniv_dam": True,
            "regions_hit": 13,
            "engagements": 192,
            "fiercest_axis": "코스탼티니우카",
            "city_hits": hits,
            "kyiv_hit": True,
            "mi6": True,
            "mi6_named": True,
            "mi6_total": True,
            "mi6_month": True,
            "fake_transcript": True,
            "nuclear_blame": True,
        }
        text = "\n".join(collect.build_points(facts))
        self.assertIn("교전은 192회", text)
        self.assertIn("코스탼티니우카", text)
        self.assertIn("순항미사일 25발과 드론 92대", text)
        self.assertIn("13개 주", text)
        self.assertIn("댐 통행이 멈췄고", text)
        self.assertNotIn("키이우가 공격받았고", text)
        self.assertIn("60만", text)
        self.assertIn("160만", text)
        self.assertIn("녹취록", text)
        self.assertIn("핵시설", text)

    def test_doubled_url_and_kherson_infant(self):
        self.assertEqual(
            collect.canonical_url(
                "https://www.ukrinform.nethttps://www.ukrinform.net/rubric-emergencies/1.html"
            ),
            "https://www.ukrinform.net/rubric-emergencies/1.html",
        )
        hit = collect.extract_city_hit("Russian drone attack on Kherson injures three adults and infant")
        self.assertEqual(hit["label"], "헤르손")
        self.assertEqual(hit["injured"], 4)
        self.assertEqual(hit["children"], 1)

    def test_html_escapes_titles(self):
        report = {
            "coverage_date": "2026-12-01",
            "collected_at": "2026-12-01T17:40+09:00",
            "window_hours": 36,
            "points": ["요지 <script>"],
            "axis_lines": [],
            "items": [
                {
                    "published": "",
                    "published_label": "12-01 17:00",
                    "source": "시험",
                    "section": "세계",
                    "language": "ko",
                    "title": "제목 <b>",
                    "summary": "",
                    "url": "https://example.test/?q=1&x=2",
                    "origin": "test",
                }
            ],
            "errors": [],
            "notes": ["각주"],
        }
        html = collect.render_html(report)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("&amp;x=2", html)
        self.assertIn("제목 &lt;b&gt;", html)

    def test_write_report_roundtrip(self):
        report = collect.collect(now=NOW, fetch=fake_fetch, hours=36)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            collect.write_report(report, root)
            saved = json.loads((root / "data" / "daily" / "2026-12-01.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["coverage_date"], "2026-12-01")
            self.assertTrue((root / "briefings" / "2026-12-01.md").exists())
            self.assertIn("2026-12-01", (root / "index.html").read_text(encoding="utf-8"))

    def test_x_sidecar_leads_the_briefing(self):
        report = collect.collect(now=NOW, fetch=fake_fetch, hours=36)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sidecar = root / "data" / "x"
            sidecar.mkdir(parents=True)
            (sidecar / "2026-12-01.json").write_text(
                json.dumps(
                    {
                        "note": "계정 글과 뉴스 묶음을 구분합니다.",
                        "lead": "나라별 한 줄",
                        "countries": [{"name": "우크라이나", "points": ["우크라이나 문장"]}],
                        "points": ["엑스 요지 <안전>"],
                        "posts": [
                            {
                                "published_label": "12-01 18:20",
                                "source": "ZelenskyyUa",
                                "text": "드론 123대",
                                "url": "https://x.com/ZelenskyyUa/status/1",
                            }
                        ],
                        "stories": [
                            {
                                "published_label": "12-01 22:00",
                                "name": "묶음 제목",
                                "summary": "요약 & 주의",
                                "url": "https://x.com/i/trending/1",
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            collect.write_report(report, root)
            saved = json.loads((root / "data" / "daily" / "2026-12-01.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["x_points"][0], "엑스 요지 <안전>")
            page = (root / "briefings" / "2026-12-01.md").read_text(encoding="utf-8")
            html = (root / "briefings" / "2026-12-01.html").read_text(encoding="utf-8")
            index = (root / "index.html").read_text(encoding="utf-8")
            self.assertLess(page.index("## 여러 나라 종합"), page.index("## X에서 본 동향"))
            self.assertLess(page.index("## X에서 본 동향"), page.index("## 통신 집계"))
            self.assertIn("### 우크라이나", page)
            self.assertIn("나라별 한 줄", index)
            self.assertIn("드론 123대", page)
            self.assertIn("묶음 제목", page)
            self.assertIn("엑스 요지 &lt;안전&gt;", html)
            self.assertNotIn("<안전>", html)
            self.assertIn("요약 &amp; 주의", html)
            self.assertIn("나라별 한 줄", index)
            self.assertIn("우크라이나 문장", html)


if __name__ == "__main__":
    unittest.main()
