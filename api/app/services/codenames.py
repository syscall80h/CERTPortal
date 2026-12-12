import secrets

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models import Case

ADJECTIVES = [
    "AMBER", "ASHEN", "BLIND", "BRASS", "BRIGHT", "BROKEN", "CALM", "CINDER", "COLD", "COPPER",
    "CRIMSON", "DARK", "DRY", "DUSK", "EMBER", "FALLEN", "FROZEN", "GILDED", "GREY", "HOLLOW",
    "IRON", "IVORY", "JADE", "LAST", "LONE", "LUNAR", "MUTED", "NORTH", "OPAL", "PALE",
    "PLAIN", "QUIET", "RAPID", "SILENT", "SILVER", "SOLAR", "STEEL", "STILL", "WHITE", "WILD",
]
NOUNS = [
    "ANCHOR", "ARROW", "BASALT", "BEACON", "CANOPY", "CINDER", "COMET", "CROWN", "DELTA", "EMBER",
    "FABLE", "FALCON", "FORGE", "GLACIER", "HARBOR", "HORIZON", "JUNIPER", "LANTERN", "LATTICE", "MERIDIAN",
    "MIRROR", "ORCHARD", "PRISM", "QUARRY", "RAVEN", "RIDGE", "SPIRE", "STRAND", "SUMMIT", "TESSERA",
    "THICKET", "TIDE", "TIMBER", "VESSEL", "VORTEX", "WARDEN", "WILLOW", "ZENITH", "HALCYON", "PARAPET",
]


def new_codename(db: Session) -> str:
    """Two random words, unique among cases."""
    for _ in range(50):
        candidate = f"{secrets.choice(ADJECTIVES)} {secrets.choice(NOUNS)}"
        if not db.scalar(select(exists().where(Case.codename == candidate))):
            return candidate
    raise RuntimeError("Could not generate a unique codename")
