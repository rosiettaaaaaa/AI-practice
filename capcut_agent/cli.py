"""1단 CLI: 무음 컷 → 점프컷 드래프트.

python -m capcut_agent.cli input.mp4 [--name 이름] [--noise -35] [--min-silence 0.5] [--pad 0.12]
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

from .draft import build_draft
from .env_check import check
from .silence import SilenceParams, silence_cut


def _fmt(sec: float) -> str:
    m, s = divmod(sec, 60)
    return f"{int(m):02d}:{s:05.2f}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="capcut_agent")
    ap.add_argument("video")
    ap.add_argument("--name", help="드래프트 이름 (기본: 파일명_시각)")
    ap.add_argument("--draft-root", help="캡컷 드래프트 폴더 (기본: OS별 자동)")
    ap.add_argument("--noise", type=float, default=-35.0, help="무음 기준 dB (기본 -35)")
    ap.add_argument("--min-silence", type=float, default=0.5, help="컷할 최소 무음 길이 초 (기본 0.5)")
    ap.add_argument("--pad", type=float, default=0.12, help="말 앞뒤 여유 초 (기본 0.12)")
    args = ap.parse_args(argv)

    video = Path(args.video)
    if not video.is_file():
        print(f"파일 없음: {video}", file=sys.stderr)
        return 1

    root = args.draft_root
    if not root:
        env = check()
        if env.draft_root is None:
            print("캡컷 드래프트 폴더를 못 찾았습니다. python -m capcut_agent.env_check 로 확인하거나 --draft-root 지정.",
                  file=sys.stderr)
            return 1
        root = env.draft_root

    p = SilenceParams(noise_db=args.noise, min_silence=args.min_silence, pad=args.pad)
    duration, silences, keeps = silence_cut(str(video), p)
    kept = sum(e - s for s, e in keeps)
    print(f"silence  원본 {_fmt(duration)} · 무음 {len(silences)}개 · 보존 {len(keeps)}구간 {_fmt(kept)} "
          f"({kept / duration:.0%})")

    name = args.name or f"{video.stem}_{datetime.now():%m%d_%H%M%S}"
    r = build_draft(video, keeps, root, name)
    print(f"draft    {r.name} · {r.segments}컷 · {_fmt(r.timeline_us / 1e6)}")
    print(f"         {r.path}")
    print("\n캡컷 홈 화면에서 드래프트를 열어 처음부터 끝까지 재생해 확인해 주세요.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
