from dataclasses import dataclass


@dataclass(frozen=True)
class Health:
    """The state of each part of the app: True means up."""

    parts: dict[str, bool]

    @property
    def healthy(self) -> bool:
        return all(self.parts.values())
