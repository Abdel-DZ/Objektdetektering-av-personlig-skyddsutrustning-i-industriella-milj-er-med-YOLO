# tests/test_device.py

import realtime.device as device


def test_normalize_old_and_new_values():
    assert device.normalize(None) == "auto"
    assert device.normalize("auto") == "auto"
    assert device.normalize("cpu") == "cpu"
    for v in ("gpu", "0", 0, "cuda", "cuda:0"):
        assert device.normalize(v) == "gpu"


def test_cpu_never_touches_cuda(monkeypatch):
    monkeypatch.setattr(device, "start_cuda", lambda: (_ for _ in ()).throw(AssertionError("no")))
    assert device.resolve_device("cpu") == ("cpu", "CPU")


def test_gpu_start_failure_falls_back_to_cpu(monkeypatch):
    import types, sys
    fake = types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: True))
    monkeypatch.setitem(sys.modules, "torch", fake)

    def boom():
        raise RuntimeError("driver")

    monkeypatch.setattr(device, "start_cuda", boom)
    assert device.resolve_device("auto") == ("cpu", "CPU (GPU kunde inte startas)")
