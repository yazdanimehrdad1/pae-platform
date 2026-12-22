"""Typed errors. The app maps each to an HTTP status (app.py)."""


class OptimizerError(Exception):
    """Base of this service's errors."""


class NotFoundError(OptimizerError):
    """The study or tariff doesn't exist (404)."""


class StudyNotReadyError(OptimizerError):
    """The study still misses inputs; the checklist says which (422)."""


class SizingInputError(OptimizerError):
    """The inputs can't be sized: no readings, a point that isn't power, ... (422)."""


class SchedulingInputError(OptimizerError):
    """A scheduling problem is inconsistent: series of different lengths, a state of charge
    outside the battery's window, an unknown time zone, ... (422)."""


class SchedulingSolveError(OptimizerError):
    """The dispatch LP had no optimal solution (500): a bug or a broken input, never normal."""


class BackendOtError(OptimizerError):
    """backend-ot failed or answered something unexpected (502)."""


class BackendOtRefusedError(OptimizerError):
    """backend-ot refused the request: no or an expired login, or no access to the site (403)."""


class TariffInputError(OptimizerError):
    """A tariff that can't be stored or billed: malformed, or a version that doesn't exist (422)."""


class TariffInUseError(OptimizerError):
    """The tariff can't be deleted: studies still use it (409)."""
