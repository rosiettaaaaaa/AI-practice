# AI-practice
AI 연습장

## 캡컷 에이전트 (capcut_agent)

한국어 토킹 영상 자동 편집기. mp4/mov → 캡컷 드래프트 (무음·잔말·NG 컷 + 자막).

| 단계 | 내용 | 상태 |
|---|---|---|
| 0 | OS 감지 + 환경 점검 | ✅ |
| 1 | silence_detect + build_draft → 점프컷 드래프트 | ✅ 빌드 완료 · **캡컷 재생 검증 대기** |
| 2 | FastAPI + 정적 HTML (drag/drop + SSE stepper) | |
| 3 | whisper Transcript + 세그먼트 자막 | |
| 4 | filler_ng + cuts (잔말/NG 통합 컷) | |
| 5 | 영상 프리뷰 + 보존 구간 마킹 (`[` `/` `]`) | |

### 설치

```bash
pip install -r requirements.txt
python -m capcut_agent.env_check     # Step 0
```

- Mac: `brew install python@3.11 ffmpeg`
- Windows: python.org 설치 + `winget install ffmpeg`
- 캡컷은 설치 후 1회 실행해서 드래프트 폴더를 만들어 둘 것

### 1단 실행

```bash
python -m capcut_agent.cli 내영상.mp4
# 옵션: --noise -35 (dB) --min-silence 0.5 (초) --pad 0.12 (초) --name 드래프트이름
```

캡컷 홈 → 새 드래프트 열기 → **처음부터 끝까지 재생**해서 확인.
(빌드 성공 ≠ 검증. 말끝 잘림/숨소리 남음/싱크 어긋남 여부를 귀로 확인)

### pycapcut 함정 보정 (`capcut_agent/draft.py`)

- `draft_info.json`: 최신 캡컷은 `draft_content.json` 대신 이걸 읽음 → 둘 다 기록
- `tm_duration`: pycapcut은 0으로 둠 → 실제 타임라인 길이(μs)로 패치
- 샌드박스: 원본을 드래프트 폴더 `media/` 안으로 하드링크(불가 시 복사)
- `draft_id`: 템플릿 고정값 → 드래프트마다 새 UUID
- 세로 폰 영상: rotation 90/270이면 캔버스 가로·세로 교체
