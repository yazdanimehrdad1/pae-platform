"""The points CSV's parsed rows, problems and import plan (helpers/device_points/points_csv*.py).

Plain dataclasses, not API models: the API answers with PointsCsvImportResult (api_models).
"""

from dataclasses import dataclass, field
from typing import Literal, Protocol

from schemas.api_models.types import DataType, PointClass, Severity, register_size

PollKind = Literal["holding", "input", "coils"]


@dataclass(frozen=True)
class CsvProblem:
    line: int | None  # 1 = the header
    column: str | None
    message: str


@dataclass(frozen=True)
class CsvPoint:
    """One parsed, valid row: a whole NATIVE point."""

    line: int
    name: str
    poll_kind: PollKind
    address: int
    data_type: DataType
    scale_factor: float
    unit: str | None
    byte_order: str
    word_order: str
    point_class: PointClass | None
    severity: Severity | None
    record_enabled: bool
    enum_detail: dict[str, str] | None
    bitfield_detail: dict[str, str] | None

    @property
    def size(self) -> int:
        return register_size(self.data_type)


class StoredPoint(Protocol):
    """What the plan reads of an existing point (the ORM row or a response model)."""

    @property
    def name(self) -> str: ...
    @property
    def category(self) -> str: ...
    @property
    def poll_kind(self) -> str | None: ...
    @property
    def address(self) -> int: ...
    @property
    def size(self) -> int: ...
    @property
    def data_type(self) -> str: ...
    @property
    def scale_factor(self) -> float | None: ...
    @property
    def unit(self) -> str | None: ...
    @property
    def byte_order(self) -> str: ...
    @property
    def word_order(self) -> str: ...
    @property
    def point_class(self) -> str | None: ...
    @property
    def severity(self) -> str | None: ...
    @property
    def record_enabled(self) -> bool: ...
    @property
    def enum_detail(self) -> dict[str, str] | None: ...
    @property
    def bitfield_detail(self) -> dict[str, str] | None: ...
    @property
    def profile_point_key(self) -> str | None: ...
    @property
    def deleted_at(self) -> object | None: ...


@dataclass
class ImportPlan:
    created: list[CsvPoint] = field(default_factory=list)
    updated: list[tuple[CsvPoint, list[str]]] = field(default_factory=list)  # point, changed fields
    unchanged: list[CsvPoint] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)  # active NATIVE points not in the file
    problems: list[CsvProblem] = field(default_factory=list)


@dataclass(frozen=True)
class RegisterRange:
    """The registers one point takes, for the overlap check of an import."""

    name: str
    poll_kind: str
    first: int
    last: int
    line: int | None  # None: a point already on the device
