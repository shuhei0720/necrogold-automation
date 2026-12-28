"""Temporary: every former layer is the product (removed with this file)."""
from contextlib import contextmanager


def _same(*names):
    if len(names) == 1 and isinstance(names[0], type):
        return names[0]
    return lambda cls: cls


without_unsent_replan = without_idle_band_late_retake = without_crack_restart = _same
without_doorway_wait = without_doorway_first = without_doorway_empty = without_far_gold_gap = _same
without_empty_walk = without_retake_worker_time = without_first_view_limit = _same
without_motion_memory = without_first_view_flicker = without_still_frame = _same


def _core(core):
    return core


earlier_rules_core = without_one_press_core = without_test154_partial_core = without_still_frame_core = _core


@contextmanager
def still_frame_layer(cls):
    yield


controller_layer = motion_memory_layer = still_frame_layer
