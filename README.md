# 우크라이나 동향

매일 우크라이나 전황과 한국 언론 제목을 모아 둡니다.

```bash
python3 collect.py
```

결과 파일:

- `data/daily/YYYY-MM-DD.json`, `.csv` — 수집 원본
- `briefings/YYYY-MM-DD.md`, `.html` — 그날의 동향
- `index.html` — 날짜 목록

수집 범위는 최근 36시간의 우크린포름 전쟁 섹션, 아르미야인포름, BBC 우크라이나어 방송, 한국 언론 RSS와 네이버 뉴스 검색의 최근 1일입니다. 제목이나 요약에 우크라이나 관련 말이 있는 한국 기사만 남깁니다.

인명과 장비 수치는 우크라이나 총참모부 발표를 우크린포름이 전한 값입니다. 총참모부 누리집은 직접 열지 않으므로 축별 기록은 우크린포름 기사에서 읽습니다.

저장소에 합쳐진 뒤 GitHub Actions가 한국시간 16:00에 `collect.py`를 실행합니다. 수동 실행은 Actions의 Daily Ukraine briefing에서 할 수 있습니다.

## 2023년 스냅샷

`UKR_news1_230212.html`, `UKR_news1_today.html`, `UKR_news1.html`은 2023년 2월 12일, 2월 16일, 3월 24일에 만든 네이버 뉴스 표입니다. 당시 수집 스크립트는 저장소에 없습니다. `data.txt`는 그때 지운 pins 목록입니다.
