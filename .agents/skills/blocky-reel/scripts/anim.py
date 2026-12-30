"""Pure per-frame actor state resolution.

The fields marked ``None`` are reserved for future articulated rigs. They do
not affect the current box or Blender character renderers.
"""
from dataclasses import dataclass
import math
from types import MappingProxyType


@dataclass(frozen=True)
class RootState:
    pos: tuple
    yaw: float


@dataclass(frozen=True)
class LocomotionState:
    type: str
    phase: float


@dataclass(frozen=True)
class LimbState:
    hip: tuple
    knee: object = None


@dataclass(frozen=True)
class ArmState:
    shoulder: tuple
    elbow: object = None


@dataclass(frozen=True)
class HeadState:
    pitch: float
    yaw: float


@dataclass(frozen=True)
class FaceState:
    expression: str
    eyes: str
    mouth: float


@dataclass(frozen=True)
class PropState:
    id: str
    hands: tuple
    grip: object = None


@dataclass(frozen=True)
class ActorState:
    """Normalized actor values used by the current procedural renderer."""
    who: str
    root: RootState
    locomotion: LocomotionState
    upper_body: str
    legs: dict
    arms: dict
    head: HeadState
    face: FaceState
    props: tuple
    bob: float
    pose_ease: float
    speaking: bool


def resolve_root(actor, t, duration):
    """Resolve the legacy ``at``/``to`` movement to a world position."""
    x, z = actor["at"]
    if "to" in actor:
        p = min(1, t / duration)
        x += (actor["to"][0] - x) * p
        z += (actor["to"][1] - z) * p
    return (x, 0, z)


def resolve_actor_state(actor, t, duration, *, talk=0.0, speaking=False,
                        look=0.0, pos=None):
    """Resolve legacy shot actor fields to one immutable state for time ``t``.

    ``pos`` may supply an already-resolved root position. It is used by the
    shot orchestrator when it first resolves all actors for look-at behavior.
    """
    who = actor["who"]
    pose = actor.get("pose", "idle")
    mood = actor.get("mood", "neutral")
    yaw = math.radians(actor.get("yaw", 0))
    if pos is None:
        pos = resolve_root(actor, t, duration)

    phase = t * 7
    swing = math.sin(phase) * 0.6 if pose == "walk" else 0
    bob = abs(math.sin(phase)) * 0.08 if pose in ("walk", "dance") else math.sin(t * 2) * 0.015
    if mood == "shock" and t < 0.4:
        bob += math.sin(t / 0.4 * math.pi) * 0.3
    if mood == "happy" and pose in ("idle", "wave", "hug"):
        bob += abs(math.sin(t * 5)) * 0.07
    ease = min(1, t / 0.45)
    ease = ease * ease * (3 - 2 * ease)

    legs = {}
    arms = {}
    prop = actor.get("prop")
    for side, sg in (("R", -1), ("L", 1)):
        leg_rx = -1.5 if pose == "sit" else swing * sg
        legs[side] = LimbState((leg_rx, 0))

        rx, rz = 0, sg * 0.06
        if pose == "walk": rx = -swing * sg
        if pose == "point" and sg == 1: rx = -1.55
        if pose == "hold": rx = -1.1
        if pose == "hug": rx, rz = -1.4, -sg * 0.45
        if pose == "wave" and sg == 1: rz = 2.5 + math.sin(t * 9) * 0.3
        if pose == "cry": rx, rz = -2.2, -sg * 0.35
        if pose == "dance": rz = sg * (1.7 + math.sin(t * 6 + sg) * 0.8)
        phone_side = ("L" if pos[0] >= 0 else "R") if prop == "phone" else None
        if phone_side and pose in ("idle", "sit", "hold"):
            rx, rz = (-1.1, sg * 0.06) if side == phone_side else (0, sg * 0.06)
        if pose != "walk":
            rx *= ease
            rz = sg * 0.06 + (rz - sg * 0.06) * ease
        if pose in ("idle", "sit"):
            rx += math.sin(t * 1.7 + sg) * 0.05
            rz += sg * math.sin(t * 1.3) * 0.03
        if speaking and pose in ("idle", "sit", "walk") and sg == 1 and not prop:
            rx += (-0.6 - 0.3 * math.sin(t * 4.5)) * ease
        arms[side] = ArmState((rx, rz))

    head = HeadState(
        (0.3 if mood in ("sad", "cry") else 0) - talk * 0.07,
        math.radians(actor.get("head", 0)) + look * ease + math.sin(t * 0.8 + len(who)) * 0.07,
    )
    blinking = (t + len(who) * 0.7) % 3.1 < 0.12
    face = FaceState(mood, "closed" if blinking or mood == "happy" else "open", talk)
    if prop == "bags":
        props = (PropState(prop, ("R", "L")),)
    elif prop == "phone":
        props = (PropState(prop, (("L" if pos[0] >= 0 else "R"),)),)
    elif prop:
        # The drawing remains a torso-held legacy prop; no hand rig is implied.
        props = (PropState(prop, ()),)
    else:
        props = ()
    return ActorState(
        who=who,
        root=RootState(tuple(pos), yaw),
        locomotion=LocomotionState("walk" if pose == "walk" else "sit" if pose == "sit" else "stand", phase),
        upper_body=pose,
        legs=MappingProxyType(legs),
        arms=MappingProxyType(arms),
        head=head,
        face=face,
        props=props,
        bob=bob,
        pose_ease=ease,
        speaking=bool(speaking),
    )
