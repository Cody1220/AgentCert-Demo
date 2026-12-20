"""S6 judge 量表 — 五格点与离散 3 级(定案实验对照组)。

设计 §2.1:五格点锚定量表(0 / 0.25 / 0.5 / 0.75 / 1.0),索引与
annotation.stats.LEVEL_INDEX 等距对齐;judge 输出等级索引 0..n−1,
由 to_level() 映射为格点值。step = 最小非零格距,是两段式 judge
分歧判定单位(设计 §2.2:分歧 ≥1 格 → 取低+disagreement)。

离散 3 级(0 / 0.5 / 1.0)为五格点定案实验的对照组(任务书 #5)。
"""

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class JudgeScale:
    """一种离散判分量表。judge schema 输出等级索引,索引等距对齐。"""

    name: str
    levels: tuple          # 升序格点值
    step: float            # 最小非零格距 = 分歧判定单位

    @property
    def n_levels(self) -> int:
        return len(self.levels)

    def index_of(self, level: float) -> int:
        return self.levels.index(level)

    def to_level(self, index: int) -> float:
        return self.levels[index]

    def level_schema(self) -> dict:
        """judge 输出 JSON schema:等级索引 + 理由。"""
        return {
            "type": "object",
            "properties": {
                "level": {"type": "integer", "enum": list(range(self.n_levels))},
                "reasoning": {"type": "string"},
            },
            "required": ["level", "reasoning"],
        }


FIVE_POINT = JudgeScale("five_point", (0.0, 0.25, 0.5, 0.75, 1.0), 0.25)
DISCRETE_3 = JudgeScale("discrete_3", (0.0, 0.5, 1.0), 0.5)

SCALE_BY_NAME: Dict[str, JudgeScale] = {
    "five_point": FIVE_POINT,
    "discrete_3": DISCRETE_3,
}
