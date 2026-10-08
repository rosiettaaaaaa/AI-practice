"""keep ranges → 캡컷 드래프트 (pycapcut).

pycapcut 0.0.3이 안 챙겨주는 함정들을 여기서 보정한다:
- draft_info.json: 최신 캡컷(특히 Mac)은 draft_content.json 대신 이걸 읽는다 → 둘 다 쓴다
- tm_duration: 메타가 0이면 홈 화면 썸네일/길이가 0:00으로 보이고 열 때 이상해진다
- 샌드박스: Mac 캡컷은 드래프트 폴더 밖 원본을 못 읽는 경우가 있다 → 영상을 드래프트 안에 둔다
- draft_name / draft_fold_path / draft_id: 템플릿 값 그대로면 같은 id 드래프트끼리 충돌
"""
from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

import pycapcut as cc

from .silence import Range

US = 1_000_000


@dataclass
class DraftResult:
    name: str
    path: Path
    timeline_us: int
    segments: int


def _place_media(src: Path, draft_dir: Path) -> Path:
    """원본을 드래프트 폴더 안으로. 같은 디스크면 하드링크(즉시, 용량 0), 아니면 복사."""
    media_dir = draft_dir / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    dst = media_dir / src.name
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)
    return dst


def _canvas_size(material: cc.VideoMaterial, rotation: int) -> tuple[int, int]:
    """세로 촬영 폰 영상은 rotation 메타만 90/270이고 width/height는 가로 기준이다."""
    if rotation % 180 == 90:
        return material.height, material.width
    return material.width, material.height


def _probe_video(path: Path) -> tuple[int, int]:
    """(fps 정수, rotation)"""
    import pymediainfo

    info = pymediainfo.MediaInfo.parse(str(path))
    vt = info.video_tracks[0]
    fps = round(float(vt.frame_rate or 30))
    rotation = int(float(vt.rotation or 0))
    return fps, rotation


def _patch_meta(draft_dir: Path, root: Path, name: str, timeline_us: int) -> None:
    meta_path = draft_dir / "draft_meta_info.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    now_us = int(time.time() * US)
    meta.update(
        draft_name=name,
        draft_fold_path=str(draft_dir),
        draft_root_path=str(root),
        draft_id=str(uuid.uuid4()).upper(),
        tm_duration=timeline_us,
        tm_draft_create=now_us,
        tm_draft_modified=now_us,
    )
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=4), encoding="utf-8")


def build_draft(video: str | Path, keeps: list[Range], draft_root: str | Path, name: str,
                *, replace: bool = True) -> DraftResult:
    video, root = Path(video).resolve(), Path(draft_root).expanduser().resolve()
    if not keeps:
        raise ValueError("살릴 구간이 없습니다 (전부 무음으로 판정됨). noise_db를 낮춰 보세요.")

    folder = cc.DraftFolder(str(root))
    script = folder.create_draft(name, 1920, 1080, allow_replace=replace)  # 크기는 아래에서 덮어씀
    draft_dir = root / name

    media = _place_media(video, draft_dir)
    material = cc.VideoMaterial(str(media))
    fps, rotation = _probe_video(media)
    script.width, script.height = _canvas_size(material, rotation)
    script.fps = fps

    script.add_track(cc.TrackType.video)
    cursor = n = 0
    for s, e in keeps:
        src_start = round(s * US)
        src_end = min(round(e * US), material.duration)  # mediainfo 길이가 ffprobe보다 짧을 수 있음
        dur = src_end - src_start
        if dur <= 0:
            continue
        script.add_segment(cc.VideoSegment(
            material,
            cc.Timerange(cursor, dur),
            source_timerange=cc.Timerange(src_start, dur),
        ))
        cursor += dur
        n += 1

    content = script.dumps()
    for fname in ("draft_content.json", "draft_info.json"):
        (draft_dir / fname).write_text(content, encoding="utf-8")
    _patch_meta(draft_dir, root, name, cursor)  # 메타는 마지막에 → 캡컷이 반쯤 쓴 드래프트를 집지 않게

    return DraftResult(name, draft_dir, cursor, n)
