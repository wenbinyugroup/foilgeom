"""Validation result types for airfoil geometry."""

from dataclasses import dataclass

from foilgeom.exceptions import ValidationError


@dataclass(frozen=True)
class ValidationReport:
    """Errors, warnings, and metrics produced by geometry validation."""

    errors: list[str]
    warnings: list[str]
    metrics: dict[str, float]

    @property
    def ok(self) -> bool:
        """Whether validation found no errors."""
        return not self.errors

    def raise_for_errors(self) -> None:
        """Raise one actionable exception when validation found errors."""
        if self.errors:
            raise ValidationError("; ".join(self.errors))
