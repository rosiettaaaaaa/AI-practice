"""Step 0: OS 감지 + 환경 점검.

빠진 도구는 설치 명령만 출력하고 종료 코드 1로 끝낸다 (자동 설치 X).
실행: python -m capcut_agent.env_check
"""
from __future__ import annotations

import os
import platform
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

MIN_DISK_GB = 5


@dataclass
class Track:
    key: str  # "A" | "C" | "fallback"
    label: str
    asr_backend: str  # "mlx-whisper" | "faster-whisper"


@dataclass
class EnvReport:
    system: str
    machine: str
    track: Track
    ok: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)  # 설치 안내 문장
    draft_root: Path | None = None

    @property
    def ready(self) -> bool:
        return not self.missing


def detect_track(system: str | None = None, machine: str | None = None) -> Track:
    system = system or platform.system()
    machine = (machine or platform.machine()).lower()
    if system == "Darwin" and machine == "arm64":
        return Track("A", "Mac M칩", "mlx-whisper")
    if system == "Windows" and machine in ("amd64", "x86_64"):
        return Track("C", "Windows (MP4 export 보너스)", "faster-whisper")
    return Track("fallback", f"{system} {machine}", "faster-whisper")


def default_draft_root(system: str | None = None) -> Path | None:
    """캡컷 드래프트 폴더. CAPCUT_DRAFT_ROOT 환경변수가 있으면 그게 우선."""
    if env := os.environ.get("CAPCUT_DRAFT_ROOT"):
        return Path(env).expanduser()
    system = system or platform.system()
    if system == "Darwin":
        return Path.home() / "Movies/CapCut/User Data/Projects/com.lveditor.draft"
    if system == "Windows":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            return Path(local) / "CapCut/User Data/Projects/com.lveditor.draft"
    return None


def check() -> EnvReport:
    system, machine = platform.system(), platform.machine()
    track = detect_track(system, machine)
    r = EnvReport(system, machine, track)

    # Python 3.10+
    if sys.version_info >= (3, 10):
        r.ok.append(f"python {platform.python_version()}")
    elif system == "Darwin":
        r.missing.append("python 3.10+ → brew install python@3.11")
    else:
        r.missing.append("python 3.10+ → https://www.python.org/downloads/ (설치 시 'Add to PATH' 체크)")

    # ffmpeg / ffprobe
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        r.ok.append("ffmpeg")
    elif system == "Darwin":
        r.missing.append("ffmpeg → brew install ffmpeg  (brew 없으면 https://brew.sh 먼저)")
    elif system == "Windows":
        r.missing.append("ffmpeg → winget install ffmpeg  (설치 후 터미널 재시작)")
    else:
        r.missing.append("ffmpeg → sudo apt install ffmpeg")

    # CapCut 드래프트 폴더
    root = default_draft_root(system)
    if root and root.is_dir():
        r.draft_root = root
        r.ok.append(f"CapCut 드래프트 폴더 {root}")
    elif root:
        r.missing.append(f"CapCut 드래프트 폴더 없음 ({root}) → 캡컷 설치 후 1회 실행해서 새 프로젝트 하나 만들기")
    else:
        r.missing.append("CapCut 드래프트 폴더를 찾을 수 없는 OS → CAPCUT_DRAFT_ROOT 환경변수로 경로 지정")

    # 디스크 5GB+
    probe = root if root and root.exists() else Path.home()
    free_gb = shutil.disk_usage(probe).free / 1024**3
    if free_gb >= MIN_DISK_GB:
        r.ok.append(f"디스크 여유 {free_gb:.1f}GB")
    else:
        r.missing.append(f"디스크 여유 {free_gb:.1f}GB < {MIN_DISK_GB}GB → 공간 확보 필요")

    return r


def main() -> int:
    r = check()
    print(f"OS     {r.system} {r.machine}")
    print(f"트랙   {r.track.key} · {r.track.label} · ASR={r.track.asr_backend}")
    for item in r.ok:
        print(f"  ok   {item}")
    for item in r.missing:
        print(f"  누락 {item}")
    if not r.ready:
        print("\n위 항목 설치 후 다시 실행해 주세요.")
        return 1
    print("\n환경 OK → 1단 실행 가능")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
