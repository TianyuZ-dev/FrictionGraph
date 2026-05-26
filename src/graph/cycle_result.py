from dataclasses import dataclass


@dataclass
class CycleResult:
    path: tuple[str, str, str]
    score: float

    @property
    def is_anomaly(self) -> bool:
        return self.score < 0