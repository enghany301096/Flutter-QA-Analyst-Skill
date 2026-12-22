"""Shared playback bounds for frame extraction and report validation."""

RECORDING_DURATION_SLACK = 0.001


def offset_outside_recording(sec, duration_seconds):
    return duration_seconds is not None and sec > duration_seconds + RECORDING_DURATION_SLACK