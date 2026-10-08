"""무음 구간 검출 (ffmpeg silencedetect) → 살릴 구간(keep ranges) 계산."""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass

Range = tuple[float, float]  # (start_sec, end_sec)


@dataclass
class SilenceParams:
    noise_db: float = -35.0     # 이보다 작으면 무음
    min_silence: float = 0.5    # 이 길이 이상 무음만 컷
    pad: float = 0.12           # 말 앞뒤로 남길 여유 (말끝 잘림 방지)
    min_keep: float = 0.25      # 이보다 짧은 보존 구간은 버림 (잡음 튐)


def probe_duration(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(json.loads(out)["format"]["duration"])


_START = re.compile(r"silence_start: (-?[\d.]+)")
_END = re.compile(r"silence_end: (-?[\d.]+)")


def parse_silencedetect(stderr: str, duration: float) -> list[Range]:
    silences: list[Range] = []
    start: float | None = None
    for line in stderr.splitlines():
        if m := _START.search(line):
            start = max(0.0, float(m.group(1)))
        elif (m := _END.search(line)) and start is not None:
            silences.append((start, min(duration, float(m.group(1)))))
            start = None
    if start is not None:  # 파일 끝까지 무음
        silences.append((start, duration))
    return silences


def detect_silences(path: str, p: SilenceParams, duration: float) -> list[Range]:
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn",
         "-af", f"silencedetect=noise={p.noise_db}dB:d={p.min_silence}", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg silencedetect 실패: {proc.stderr[-500:]}")
    return parse_silencedetect(proc.stderr, duration)


def keep_ranges(silences: list[Range], duration: float, p: SilenceParams) -> list[Range]:
    """무음의 여집합에 pad를 붙이고, 겹치면 합치고, 너무 짧으면 버린다."""
    keeps: list[Range] = []
    cursor = 0.0
    for s, e in sorted(silences):
        if s > cursor:
            keeps.append((cursor, s))
        cursor = max(cursor, e)
    if cursor < duration:
        keeps.append((cursor, duration))

    padded = [(max(0.0, s - p.pad), min(duration, e + p.pad)) for s, e in keeps]
    merged: list[Range] = []
    for s, e in padded:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    return [(s, e) for s, e in merged if e - s >= p.min_keep]


def silence_cut(path: str, p: SilenceParams | None = None) -> tuple[float, list[Range], list[Range]]:
    """(원본 길이, 무음 구간, 살릴 구간)"""
    p = p or SilenceParams()
    duration = probe_duration(path)
    silences = detect_silences(path, p, duration)
    return duration, silences, keep_ranges(silences, duration, p)
