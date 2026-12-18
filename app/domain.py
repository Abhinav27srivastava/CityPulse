"""Plain domain objects used by the engine (independent of the database layer)."""
from dataclasses import dataclass

NODE_TYPES = {"POWER", "WATER", "TELECOM", "TRAFFIC", "EMERGENCY", "CONTROL_CENTER"}
DEP_TYPES = {"REQUIRES", "REDUNDANT", "DEGRADED_BY"}


@dataclass(frozen=True)
class Node:
    id: str
    name: str
    type: str
    criticality: int          # 1-5
    recovery_minutes: int
    latitude: float = 0.0
    longitude: float = 0.0
    backup_minutes: int = 0   # how long it keeps running after losing its supply (modeled assumption)


@dataclass(frozen=True)
class Edge:
    """Edge source -> target means: target depends on source."""
    source: str
    target: str
    dep_type: str = "REQUIRES"
    strength: float = 1.0     # 0-1
    active: bool = True
