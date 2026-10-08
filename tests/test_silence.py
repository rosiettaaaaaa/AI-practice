from capcut_agent.env_check import detect_track
from capcut_agent.silence import SilenceParams, keep_ranges, parse_silencedetect

P = SilenceParams(pad=0.1, min_keep=0.25)


def test_parse_silencedetect_handles_trailing_silence():
    err = ("[silencedetect @ 0x1] silence_start: 1.0\n"
           "[silencedetect @ 0x1] silence_end: 2.5 | silence_duration: 1.5\n"
           "[silencedetect @ 0x1] silence_start: 9.2\n")
    assert parse_silencedetect(err, 10.0) == [(1.0, 2.5), (9.2, 10.0)]


def test_keep_ranges_pads_and_clamps():
    assert keep_ranges([(1.0, 2.5)], 5.0, P) == [(0.0, 1.1), (2.4, 5.0)]


def test_keep_ranges_merges_when_pad_overlaps():
    # 0.15s 사이 말 조각은 pad 때문에 양옆 무음과 겹치지 않고 하나로 남아야 한다
    assert keep_ranges([(0.0, 1.0), (1.15, 2.0)], 3.0, P) == [(0.9, 1.25), (1.9, 3.0)]


def test_keep_ranges_drops_tiny_blips():
    assert keep_ranges([(0.0, 1.0), (1.02, 3.0)], 3.0, SilenceParams(pad=0.0, min_keep=0.25)) == []


def test_detect_track():
    assert detect_track("Darwin", "arm64").key == "A"
    assert detect_track("Windows", "AMD64").key == "C"
    assert detect_track("Darwin", "x86_64").key == "fallback"
