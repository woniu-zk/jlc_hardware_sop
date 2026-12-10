"""Shared pytest fixtures for hw-ds v3.0 dual-track tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import pytest
from PIL import Image


def write_valid_fixture(part_dir: Path) -> None:
    (part_dir / "_work").mkdir(parents=True, exist_ok=True)
    (part_dir / "spec").mkdir(parents=True, exist_ok=True)
    (part_dir / "figures").mkdir(parents=True, exist_ok=True)

    Image.new("RGB", (100, 80), (200, 220, 240)).save(part_dir / "figures" / "fig_01_p01.png")

    (part_dir / "_work" / "inspect.json").write_text(
        json.dumps(
            {
                "source_type": "pdf",
                "source_filename": "TEST123.pdf",
                "total_pages": 3,
                "source_sha256": "abc123",
                "pages": [
                    {"page": 1, "is_scanned_like": False, "is_vector_cad_like": False, "has_unmapped_glyphs": False},
                    {"page": 2, "is_scanned_like": False, "is_vector_cad_like": True, "has_unmapped_glyphs": False},
                    {"page": 3, "is_scanned_like": True, "is_vector_cad_like": False, "has_unmapped_glyphs": False},
                ],
            }
        ),
        encoding="utf-8",
    )
    (part_dir / "_work" / "rendered_pages.json").write_text(
        json.dumps([{"page": 1, "file": "p001.png"}, {"page": 2, "file": "p002.png"}]),
        encoding="utf-8",
    )
    pages_text_dir = part_dir / "_work" / "pages_text"
    pages_text_dir.mkdir(parents=True, exist_ok=True)
    (pages_text_dir / "p001.txt").write_text(
        "Absolute Maximum Ratings: VCC max 6.0 V.\n"
        "Recommended Operating Conditions: VCC 2.7V to 5.5V.\n"
        "Electrical Characteristics: IQ typ 10 µA.\n",
        encoding="utf-8",
    )
    (pages_text_dir / "p002.txt").write_text(
        "Package Mechanical Outline QFN-4: Body X 3.00 ±0.10 mm.\n",
        encoding="utf-8",
    )

    pins = {
        "schema_version": "3.0",
        "part_number": "TEST123",
        "device_class": "ic",
        "package_or_connector": "QFN-4 + EP",
        "summary": "Test IC",
        "pin_count": 3,
        "has_exposed_pad": True,
        "omitted_pins": [],
        "pins": [
            {
                "pin_number": "1",
                "pin_name": "VCC",
                "io_type": "Power",
                "unconnected_action": "tie_to_vdd",
                "function": "Supply",
                "schematic_note": "Decouple with 100nF",
                "source_page": 1,
            },
            {
                "pin_number": "S1-1",
                "pin_name": "GND",
                "io_type": "Ground",
                "function": "Ground",
                "source_page": 1,
            },
            {
                "pin_number": "EP",
                "pin_name": "EPAD",
                "io_type": "ThermalPad",
                "unconnected_action": "tie_to_gnd",
                "function": "Thermal pad",
                "source_page": 1,
            },
        ],
    }
    sch = {
        "schema_version": "3.0",
        "part_number": "TEST123",
        "absolute_maximum_ratings": [
            {"parameter": "VCC", "max_val": "6.0", "unit": "V", "source_page": 1}
        ],
        "power_rails": [
            {"rail_name": "VCC", "voltage_min": "2.7V", "voltage_max": "5.5V", "source_page": 1}
        ],
        "key_electrical_characteristics": [
            {"parameter": "IQ", "typ_val": "10", "unit": "µA", "source_page": 1}
        ],
        "external_components": [
            {"ref_or_role": "C1", "value_spec": "100nF", "connected_pins": ["VCC", "GND"], "source_page": 1}
        ],
        "cross_check": {
            "pinout_vs_schematic_status": "passed",
            "dimensions_vs_drawing_status": "passed",
            "units_and_magnitude_status": "passed",
            "pages_visually_inspected": [1, 2],
        },
    }
    pcb = {
        "schema_version": "3.0",
        "part_number": "TEST123",
        "package_or_connector_type": "QFN-4",
        "pinout_view": "top_view",
        "land_pattern_view": "top_view",
        "dimensions": [
            {"feature": "Body X", "nominal": "3.00", "tolerance": "±0.10", "unit": "mm", "source_page": 2}
        ],
        "land_pattern_and_pad_notes": ["Pad 0.5x0.3mm"],
    }
    figs = {
        "schema_version": "3.0",
        "figures": [
            {
                "figure_id": "fig_01",
                "file_name": "figures/fig_01_p01.png",
                "source_page": 1,
                "figure_type": "pinout_diagram",
                "title": "Pinout",
                "summary": "Pinout diagram",
            }
        ],
    }
    (part_dir / "spec" / "pins.json").write_text(json.dumps(pins), encoding="utf-8")
    (part_dir / "spec" / "schematic_spec.json").write_text(json.dumps(sch), encoding="utf-8")
    (part_dir / "spec" / "pcb_spec.json").write_text(json.dumps(pcb), encoding="utf-8")
    (part_dir / "spec" / "figures.json").write_text(json.dumps(figs), encoding="utf-8")


@pytest.fixture
def make_valid_part() -> Callable[[Path], None]:
    return write_valid_fixture
