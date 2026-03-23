"""Domain errors for Noita management operations."""


class KynoiToolError(Exception):
    """Base exception for application-specific failures."""


class SteamInstallNotFoundError(KynoiToolError):
    """Raised when the Steam installation or Noita app manifest cannot be found."""


class NoitaExecutableNotFoundError(KynoiToolError):
    """Raised when the Noita executable cannot be resolved."""


class PlayerXmlError(KynoiToolError):
    """Raised when the active player XML cannot be read or updated."""


class DamageModelComponentNotFoundError(PlayerXmlError):
    """Raised when the root DamageModelComponent is missing."""


class HealthAttributeError(PlayerXmlError):
    """Raised when hp or max_hp cannot be resolved as valid numbers."""


class WalletComponentNotFoundError(PlayerXmlError):
    """Raised when the root WalletComponent is missing."""


class MoneyAttributeError(PlayerXmlError):
    """Raised when wallet money cannot be resolved as a valid integer."""


class SnapshotError(KynoiToolError):
    """Raised when snapshot save or restore operations fail."""


class SnapshotNotFoundError(SnapshotError):
    """Raised when the requested snapshot does not exist."""


class WorldStatsError(KynoiToolError):
    """Raised when world stats cannot be resolved or parsed."""


class WorldStatsNotFoundError(WorldStatsError):
    """Raised when no stats session file is available."""
