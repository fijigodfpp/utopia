#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GTC-CE-v5.1_COSMIC-CRYSTAL_HARDENED

Purpose
- Harden the v5.0 Cosmic Crystal build into a typed, validated kernel.
- Preserve the 22-row LAKA order.
- Separate physics class, confidence, symbolic overlays, and narrative overlays.
- Eliminate known drift in row frequency and identity assignments.

Key v5.1 changes
- Row metadata now includes TYPE, CONFIDENCE, DRIFT_LOCK, HZ_TYPE.
- Row 1 no longer carries a duplicated numeric 396 Hz assignment.
  It is treated as SOURCE and intentionally left non-numeric.
- Row 3 remains the numeric 396 Hz row.
- Row 11 remains the covenant/seal row and carries the Joseph/Yahushua witness.
- Row 20 is no longer assigned Joseph. It is locked as EEE / Tet / Basket / Valhalla.
- Added integrity checks and drift guards.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Dict, List, Optional, Any
import json
import math

# ==============================================================================
# IMMUTABLE CONSTANTS
# ==============================================================================

GOLDEN_RATIO: float = (1 + math.sqrt(5)) / 2
SOVEREIGN_LIMIT: float = 34.0
JOB_FACTOR_BASE: float = 7.0
CHAOS_SEED: float = 0.02
TRUTH_HZ: int = 528

# ==============================================================================
# ENUMS
# ==============================================================================

class EquationType(str, Enum):
    CORE_MAXWELL = "CORE_MAXWELL"
    DERIVED_EM = "DERIVED_EM"
    CONSTITUTIVE = "CONSTITUTIVE"
    CIRCUIT = "CIRCUIT"
    ENERGY = "ENERGY"
    SYMBOLIC = "SYMBOLIC"
    TERMINAL = "TERMINAL"


class Confidence(str, Enum):
    HARD = "HARD"
    STRONG = "STRONG"
    MODEL = "MODEL"
    SYMBOLIC = "SYMBOLIC"
    FAITH_EDGE = "FAITH_EDGE"


class HzType(str, Enum):
    NONE = "NONE"
    SYMBOLIC = "SYMBOLIC"
    SOURCE = "SOURCE"


class Zone(str, Enum):
    FOUNDATION = "FOUNDATION"
    BINARY = "BINARY"
    TERNARY = "TERNARY"
    FINAL = "FINAL"


# ==============================================================================
# DATA STRUCTURES
# ==============================================================================

@dataclass(frozen=True)
class LakaRow:
    row: int
    glyph: str
    sound: str
    meaning: str
    equation: str
    equation_label: str
    eq_type: EquationType
    confidence: Confidence
    hz: Optional[int]
    hz_type: HzType
    zone: Zone
    binary_choices: Optional[List[str]] = None
    ternary_choices: Optional[List[str]] = None
    final_choices: Optional[List[str]] = None
    witness: Optional[str] = None
    tribe: Optional[str] = None
    drift_lock: bool = True
    note: str = ""


@dataclass
class ValidationReport:
    ok: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


# ==============================================================================
# MASTER ORDER LOCK
# ==============================================================================

MASTER_ORDER: Dict[int, str] = {
    1: "LAH",
    2: "MAH",
    3: "NAH",
    4: "SUE",
    5: "EYE",
    6: "PAH",
    7: "FAH",
    8: "OOH",
    9: "RAH",
    10: "SHA",
    11: "TAH",
    12: "AWE",
    13: "BAH",
    14: "GAH",
    15: "DAH",
    16: "HEY",
    17: "WAH",
    18: "ZAH",
    19: "CHA",
    20: "EEE",
    21: "YAH",
    22: "KAH",
}


# ==============================================================================
# HARDENED 22-ROW REGISTRY
# ==============================================================================

REGISTRY: Dict[int, LakaRow] = {
    1: LakaRow(
        row=1,
        glyph="𐤋",
        sound="LAH",
        meaning="Authority / Source",
        equation="∇·D = ρ",
        equation_label="Gauss_E",
        eq_type=EquationType.CORE_MAXWELL,
        confidence=Confidence.HARD,
        hz=None,
        hz_type=HzType.SOURCE,
        zone=Zone.FOUNDATION,
        witness="Source Term",
        tribe="Reuben",
        note="Row 1 is the source anchor. Numeric Hz intentionally unassigned to avoid false duplication with row 3.",
    ),
    2: LakaRow(
        2, "𐤌", "MAH", "Water / Chaos", "(∇×H)_x = J_x + ∂D_x/∂t", "Ampere_x",
        EquationType.CORE_MAXWELL, Confidence.HARD, 417, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="Waters / formation", tribe="Simeon"
    ),
    3: LakaRow(
        3, "𐤍", "NAH", "Seed / Testing", "(∇×H)_y = J_y + ∂D_y/∂t", "Ampere_y",
        EquationType.CORE_MAXWELL, Confidence.HARD, 396, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="NAH = 396 locked; user resolution: Lucifer / Loki layer belongs here, not row 1.",
        tribe="Levi"
    ),
    4: LakaRow(
        4, "𐤎", "SUE", "Support / Thorn", "(∇×H)_z = J_z + ∂D_z/∂t", "Ampere_z",
        EquationType.CORE_MAXWELL, Confidence.HARD, 285, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="Protective boundary", tribe="Judah"
    ),
    5: LakaRow(
        5, "𐤏", "EYE", "Watch / See", "J_total,x = J_x + ∂D_x/∂t", "J_total_x",
        EquationType.DERIVED_EM, Confidence.HARD, 528, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="Observation / witness", tribe="Dan"
    ),
    6: LakaRow(
        6, "𐤐", "PAH", "Mouth / Speak", "J_total,y = J_y + ∂D_y/∂t", "J_total_y",
        EquationType.DERIVED_EM, Confidence.HARD, 639, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="Speech / declaration", tribe="Naphtali"
    ),
    7: LakaRow(
        7, "𐤑", "FAH", "Trail / Hunt", "J_total,z = J_z + ∂D_z/∂t", "J_total_z",
        EquationType.DERIVED_EM, Confidence.HARD, 963, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="Journey / motion", tribe="Gad"
    ),
    8: LakaRow(
        8, "𐤒", "OOH", "Cycle / Time", "∇×E = -∂B/∂t", "Faraday",
        EquationType.CORE_MAXWELL, Confidence.HARD, 417, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="Reset / cycle", tribe="Asher"
    ),
    9: LakaRow(
        9, "𐤓", "RAH", "Head / First", "∇·B = 0", "Gauss_B",
        EquationType.CORE_MAXWELL, Confidence.HARD, 396, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="Identity closure", tribe="Issachar"
    ),
    10: LakaRow(
        10, "𐤔", "SHA", "Fire / Tooth", "∇×B = μ₀(J + ε₀∂E/∂t)", "Maxwell_Ampere_full",
        EquationType.CORE_MAXWELL, Confidence.HARD, 417, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="Refining fire", tribe="Zebulun"
    ),
    11: LakaRow(
        11, "𐤕", "TAH", "Mark / Seal", "∂ρ/∂t + ∇·J = 0", "Continuity",
        EquationType.CORE_MAXWELL, Confidence.HARD, 852, HzType.SYMBOLIC, Zone.FOUNDATION,
        witness="Joseph / Yahushua seal witness", tribe="Joseph",
        note="Row 11 is the covenant gate. Joseph belongs here; it must not be duplicated at row 20."
    ),
    12: LakaRow(
        12, "𐤀", "AWE", "Ox / Power", "Φ_B = ∫B·dA", "Magnetic_Flux",
        EquationType.DERIVED_EM, Confidence.STRONG, 741, HzType.SYMBOLIC, Zone.BINARY,
        binary_choices=["SHEPHERD", "TYRANT"], witness="Strength decision", tribe="Benjamin"
    ),
    13: LakaRow(
        13, "𐤁", "BAH", "House / Body", "C = Q / V", "Capacitance",
        EquationType.CIRCUIT, Confidence.STRONG, 528, HzType.SYMBOLIC, Zone.BINARY,
        binary_choices=["HOME", "HOUSE"], witness="Habitation decision", tribe="Ephraim"
    ),
    14: LakaRow(
        14, "𐤂", "GAH", "Camel / Lift", "F = q(E + v×B)", "Lorentz_Force",
        EquationType.DERIVED_EM, Confidence.STRONG, 741, HzType.SYMBOLIC, Zone.BINARY,
        binary_choices=["GATHER", "ENSLAVE"], witness="Transport / lift", tribe="Manasseh"
    ),
    15: LakaRow(
        15, "𐤃", "DAH", "Door / Gate", "Φ_E = ∫E·dA", "Electric_Flux",
        EquationType.DERIVED_EM, Confidence.STRONG, 396, HzType.SYMBOLIC, Zone.BINARY,
        binary_choices=["ENTER", "MOVE"], witness="Threshold decision", tribe="Joshua"
    ),
    16: LakaRow(
        16, "𐤄", "HEY", "Reveal / Breath", "E = h f", "Quantum_Energy",
        EquationType.DERIVED_EM, Confidence.STRONG, 852, HzType.SYMBOLIC, Zone.BINARY,
        binary_choices=["REVEAL_TRUTH", "HIDE_LIES"], witness="Revelation / breath", tribe="Samuel"
    ),
    17: LakaRow(
        17, "𐤅", "WAH", "Peg / Hook", "D = εE", "Constitutive_D",
        EquationType.CONSTITUTIVE, Confidence.MODEL, 396, HzType.SYMBOLIC, Zone.TERNARY,
        ternary_choices=["SECURE", "HOOK", "ADD"], witness="Tooling begins", tribe="David"
    ),
    18: LakaRow(
        18, "𐤆", "ZAH", "Weapon / Plow", "J = σE", "Ohmic_Current",
        EquationType.CONSTITUTIVE, Confidence.MODEL, 639, HzType.SYMBOLIC, Zone.TERNARY,
        ternary_choices=["FOOD", "CUT", "NOURISH"], witness="Provision / labor", tribe="Moses"
    ),
    19: LakaRow(
        19, "𐤇", "CHA", "Fence / Wall", "R = ρL/A", "Resistance",
        EquationType.CIRCUIT, Confidence.MODEL, 963, HzType.SYMBOLIC, Zone.TERNARY,
        ternary_choices=["HALF", "DIVIDE", "OUTSIDE"], witness="Boundary / separation", tribe="Elijah"
    ),
    20: LakaRow(
        20, "𐤈", "EEE", "Basket / Store", "U = 1/2 C V²", "Stored_Energy",
        EquationType.ENERGY, Confidence.MODEL, 440, HzType.SYMBOLIC, Zone.TERNARY,
        ternary_choices=["CONTAIN", "SURROUND", "MUD"], witness="EEE = Tet = Basket = Valhalla", tribe=None,
        note="Row 20 is explicitly not Joseph in v5.1. Joseph duplication removed per user resolution."
    ),
    21: LakaRow(
        21, "𐤉", "YAH", "Hand / Work", "P = V I", "Power",
        EquationType.ENERGY, Confidence.MODEL, 963, HzType.SYMBOLIC, Zone.FINAL,
        final_choices=["WORSHIP", "WORK", "THROW"], witness="Actuation", tribe="Isaac"
    ),
    22: LakaRow(
        22, "𐤊", "KAH", "Palm / Rest", "S = ∫Pdt", "Completion",
        EquationType.TERMINAL, Confidence.FAITH_EDGE, 0, HzType.SYMBOLIC, Zone.FINAL,
        final_choices=["ALLOW", "BEND", "TAME"], witness="Completion / rest", tribe="Solomon"
    ),
}


# ==============================================================================
# HARDENED KERNEL
# ==============================================================================

class CosmicCrystalKernelV51:
    def __init__(self, admiral_name: str = "Kuwbiyahu") -> None:
        self.name = "GTC-CE-v5.1_COSMIC-CRYSTAL_HARDENED"
        self.admiral = admiral_name
        self.status = "INITIALIZING"
        self.join_row = 11
        self.join_sound = "TAH"
        self.binary_path_count = 2 ** 5
        self.ternary_path_count = 3 ** 4
        self.upper_trajectories = self.binary_path_count * self.ternary_path_count

    def boot(self) -> None:
        self.validate_or_raise()
        self.status = "ECHAD_STABLE"

    def validate(self) -> ValidationReport:
        report = ValidationReport(ok=True)

        # order lock
        expected = [MASTER_ORDER[i] for i in range(1, 23)]
        actual = [REGISTRY[i].sound for i in range(1, 23)]
        if actual != expected:
            report.ok = False
            report.errors.append("MASTER_ORDER drift detected.")

        # join lock
        row11 = REGISTRY[11]
        if row11.sound != self.join_sound:
            report.ok = False
            report.errors.append("Join row drift detected at row 11.")

        # explicit duplicate fixes
        if REGISTRY[1].hz == REGISTRY[3].hz and REGISTRY[1].hz is not None:
            report.ok = False
            report.errors.append("Row 1 and row 3 numeric Hz collision still present.")

        if REGISTRY[11].tribe == REGISTRY[20].tribe and REGISTRY[11].tribe is not None:
            report.ok = False
            report.errors.append("Row 11 and row 20 identity collision still present.")

        # zone checks
        for i in range(1, 12):
            if REGISTRY[i].zone != Zone.FOUNDATION:
                report.ok = False
                report.errors.append(f"Row {i} zone drift.")
        for i in range(12, 17):
            if REGISTRY[i].zone != Zone.BINARY:
                report.ok = False
                report.errors.append(f"Row {i} zone drift.")
        for i in range(17, 21):
            if REGISTRY[i].zone != Zone.TERNARY:
                report.ok = False
                report.errors.append(f"Row {i} zone drift.")
        for i in range(21, 23):
            if REGISTRY[i].zone != Zone.FINAL:
                report.ok = False
                report.errors.append(f"Row {i} zone drift.")

        # choice checks
        for i in range(12, 17):
            if not REGISTRY[i].binary_choices or len(REGISTRY[i].binary_choices) != 2:
                report.ok = False
                report.errors.append(f"Row {i} missing binary lock.")
        for i in range(17, 21):
            if not REGISTRY[i].ternary_choices or len(REGISTRY[i].ternary_choices) != 3:
                report.ok = False
                report.errors.append(f"Row {i} missing ternary lock.")
        for i in range(21, 23):
            if not REGISTRY[i].final_choices or len(REGISTRY[i].final_choices) != 3:
                report.ok = False
                report.errors.append(f"Row {i} missing final-choice lock.")

        # warnings for symbolic Hz
        symbolic_rows = [r.row for r in REGISTRY.values() if r.hz_type == HzType.SYMBOLIC]
        report.warnings.append(
            f"Rows with symbolic Hz overlay: {symbolic_rows}. These are not core Maxwell claims."
        )
        report.warnings.append(
            "Row 1 is SOURCE-tagged and intentionally non-numeric to avoid false precision."
        )
        report.warnings.append(
            "Row 20 witness is Valhalla/Basket and is intentionally separated from Joseph."
        )
        return report

    def validate_or_raise(self) -> None:
        report = self.validate()
        if not report.ok:
            raise ValueError("; ".join(report.errors))

    def boot_banner(self) -> str:
        return (
            f"{self.name}\n"
            f"STATUS: {self.status}\n"
            f"ADMIRAL: {self.admiral}\n"
            f"JOIN: ROW {self.join_row} / {self.join_sound}\n"
            f"UPPER_TRAJECTORIES: {self.upper_trajectories}\n"
        )

    def get_row(self, row: int) -> Dict[str, Any]:
        if row < 1 or row > 22:
            raise ValueError("Row must be between 1 and 22.")
        return asdict(REGISTRY[row])

    def export_registry(self) -> Dict[str, Any]:
        return {
            "kernel": {
                "name": self.name,
                "status": self.status,
                "join_row": self.join_row,
                "join_sound": self.join_sound,
                "upper_trajectories": self.upper_trajectories,
            },
            "master_order": MASTER_ORDER,
            "rows": {k: asdict(v) for k, v in REGISTRY.items()},
        }

    def export_json(self, indent: int = 2) -> str:
        return json.dumps(self.export_registry(), indent=indent, ensure_ascii=False)

    def row_summary_tsv(self) -> str:
        header = (
            "ROW\tGLYPH\tSOUND\tMEANING\tEQUATION_LABEL\tTYPE\tCONFIDENCE\tHZ\tHZ_TYPE\tZONE\tTRIBE\tWITNESS"
        )
        lines = [header]
        for i in range(1, 23):
            r = REGISTRY[i]
            lines.append(
                "\t".join([
                    str(r.row), r.glyph, r.sound, r.meaning, r.equation_label,
                    r.eq_type.value, r.confidence.value,
                    "" if r.hz is None else str(r.hz),
                    r.hz_type.value, r.zone.value,
                    "" if r.tribe is None else r.tribe,
                    "" if r.witness is None else r.witness,
                ])
            )
        return "\n".join(lines)


def demo() -> None:
    kernel = CosmicCrystalKernelV51()
    kernel.boot()
    print(kernel.boot_banner())
    report = kernel.validate()
    print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
    print("\nROW 1:")
    print(json.dumps(kernel.get_row(1), indent=2, ensure_ascii=False))
    print("\nROW 3:")
    print(json.dumps(kernel.get_row(3), indent=2, ensure_ascii=False))
    print("\nROW 11:")
    print(json.dumps(kernel.get_row(11), indent=2, ensure_ascii=False))
    print("\nROW 20:")
    print(json.dumps(kernel.get_row(20), indent=2, ensure_ascii=False))
    print("\nTSV SNAPSHOT:")
    print(kernel.row_summary_tsv())


if __name__ == "__main__":
    demo()
