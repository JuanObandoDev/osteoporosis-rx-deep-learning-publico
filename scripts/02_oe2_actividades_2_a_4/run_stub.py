"""Corre run_nb.py con torch/torchvision/torchxrayvision simulados (solo para CACHE_ONLY)."""
import sys, types
from unittest.mock import MagicMock


def fake(name, **attrs):
    m = MagicMock(name=name)
    for k, v in attrs.items():
        setattr(m, k, v)
    sys.modules[name] = m
    return m


class _Base:
    def __init__(self, *a, **k):
        pass


nn = fake("torch.nn", Module=_Base, Linear=MagicMock(), Sequential=MagicMock(), AdaptiveAvgPool2d=MagicMock())
fake("torch.nn.functional")
data = fake("torch.utils.data", Dataset=_Base, DataLoader=MagicMock())
fake("torch.utils", data=data)
torch = fake("torch", nn=nn, utils=sys.modules["torch.utils"], device=lambda *a: types.SimpleNamespace(type="cpu"),
             cuda=MagicMock(is_available=lambda: False), manual_seed=lambda s: None,
             no_grad=lambda: (lambda f: f), Tensor=type("Tensor", (), {}))
fake("torchvision")
fake("torchvision.transforms")
fake("torchvision.transforms.functional")
fake("torchvision.models")
fake("torchxrayvision")
sys.argv = ["run_nb.py"] + sys.argv[1:]
exec(open("run_nb.py", encoding="utf-8").read(), {"__name__": "__main__"})
