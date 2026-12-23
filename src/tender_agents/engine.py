"""Asks a model of CatBoost, without installing CatBoost (D-040).

Its authors publish apart the part that only predicts: one file of 12 MB written in C, which needs
no other library. The Dockerfile downloads it and checks its fingerprint.
"""

import ctypes
from collections.abc import Sequence
from pathlib import Path

LIBRARY = Path("/opt/catboost/libcatboostmodel.so")


class Engine:
    def __init__(self, model: Path, library: Path = LIBRARY) -> None:
        size, handle, text = ctypes.c_size_t, ctypes.c_void_p, ctypes.c_char_p
        numbers = ctypes.POINTER(ctypes.c_float)
        self._c = ctypes.CDLL(str(library))
        self._c.GetErrorString.restype = text
        self._c.ModelCalcerCreate.restype = handle
        self._c.LoadFullModelFromFile.argtypes = [handle, text]
        for count in (self._c.GetFloatFeaturesCount, self._c.GetCatFeaturesCount):
            count.argtypes, count.restype = [handle], size
        self._c.CalcModelPredictionSingle.argtypes = [
            handle, numbers, size, ctypes.POINTER(text), size, ctypes.POINTER(ctypes.c_double), size
        ]  # fmt: skip
        self._model = self._c.ModelCalcerCreate()
        self._check(self._c.LoadFullModelFromFile(self._model, str(model).encode()))
        self._expected = (
            self._c.GetFloatFeaturesCount(self._model),
            self._c.GetCatFeaturesCount(self._model),
        )

    def ask(self, numbers: Sequence[float], names: Sequence[str]) -> float:
        """The sum of its trees. An empty number is `nan`."""
        if (len(numbers), len(names)) != self._expected:
            raise ValueError("the model learnt with other facts")
        answer = ctypes.c_double()
        self._check(
            self._c.CalcModelPredictionSingle(
                self._model,
                (ctypes.c_float * len(numbers))(*numbers), len(numbers),
                (ctypes.c_char_p * len(names))(*(name.encode() for name in names)), len(names),
                ctypes.byref(answer), 1,
            )
        )  # fmt: skip
        return answer.value

    def _check(self, worked: int) -> None:
        if not worked:
            raise RuntimeError(self._c.GetErrorString().decode())
