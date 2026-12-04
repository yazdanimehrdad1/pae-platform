"""The panel types a dashboard may hold, as the UI offers them: each type's target rule and limits,
read from its panel model (schemas.dashboards.definition), so what the UI offers is what a save
accepts. Pure."""

import types
from typing import Literal, Union, get_args, get_origin

from pydantic.fields import FieldInfo

from schemas.dashboards.api import PanelNumberSpec, PanelTargetsSpec, PanelTypeSpec
from schemas.dashboards.definition import DashboardPanel

# Fields every panel has: placed and named by the editor, not options of its type.
_COMMON_FIELDS = {"id", "title", "grid", "type", "targets"}


def panel_type_specs() -> list[PanelTypeSpec]:
    """Every panel type, in the order of the DashboardPanel union (the order to offer them)."""
    union, *_metadata = get_args(DashboardPanel)
    return [_spec(panel_model) for panel_model in get_args(union)]


def _spec(panel_model: type) -> PanelTypeSpec:
    fields: dict[str, FieldInfo] = panel_model.model_fields  # type: ignore[attr-defined]
    (panel_type,) = get_args(fields["type"].annotation)
    targets = fields.get("targets")
    rule = panel_model.target_rule  # type: ignore[attr-defined]
    if (targets is None) != (rule is None):
        raise TypeError(f"{panel_model.__name__}: targets and target_rule go together")
    max_items: dict[str, int] = {}
    numbers: dict[str, PanelNumberSpec] = {}
    for name, field in fields.items():
        if name in _COMMON_FIELDS:
            continue
        number_type = _number_type(field.annotation)
        if number_type is not None:
            numbers[name] = _number_spec(field, number_type)
        elif get_origin(field.annotation) is list:
            limit = _constraint(field, "max_length")
            if limit is not None:
                max_items[name] = int(limit)
    return PanelTypeSpec(
        type=panel_type,
        targets=None
        if targets is None or rule is None
        else PanelTargetsSpec(
            accepts=rule,
            min_items=int(_constraint(targets, "min_length") or 0),
            max_items=int(_required(_constraint(targets, "max_length"), panel_model, "targets")),
        ),
        max_items=max_items,
        numbers=numbers,
    )


def _number_type(annotation: object) -> type | None:
    """int or float for a numeric field (optional or not); None for any other (bool is not one)."""
    if get_origin(annotation) in (Union, types.UnionType):
        members = [member for member in get_args(annotation) if member is not type(None)]
        return _number_type(members[0]) if len(members) == 1 else None
    if annotation is bool or get_origin(annotation) is Literal:
        return None
    return annotation if annotation in (int, float) else None  # type: ignore[return-value]


def _number_spec(field: FieldInfo, number_type: type) -> PanelNumberSpec:
    minimum = _constraint(field, "ge")
    maximum = _constraint(field, "le")
    default = field.default if isinstance(field.default, int | float) else None
    return PanelNumberSpec(
        integer=number_type is int,
        minimum=None if minimum is None else float(minimum),
        maximum=None if maximum is None else float(maximum),
        default=None if default is None else float(default),
    )


def _constraint(field: FieldInfo, attribute: str) -> float | None:
    """A Field() constraint (ge, le, min_length, max_length); pydantic keeps each as a metadata
    object with that attribute."""
    for constraint in field.metadata:
        value = getattr(constraint, attribute, None)
        if isinstance(value, int | float):
            return float(value)
    return None


def _required(value: float | None, panel_model: type, field: str) -> float:
    if value is None:
        raise TypeError(f"{panel_model.__name__}.{field} has no max_length")
    return value
