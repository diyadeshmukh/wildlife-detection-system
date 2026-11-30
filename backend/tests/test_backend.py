
"""Tests for the active MegaDetector + SpeciesNet pipeline."""

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.detection.speciesnet_video_processor import (
    TARGET_SPECIES,
    _canonical_species,
)

client = TestClient(app)


def test_health():
    response = client.get("/api/health")

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "ok"
    assert data["model"] == "MegaDetector v5a + SpeciesNet v4.0.3a"


def test_only_three_target_species_are_enabled():
    assert TARGET_SPECIES == (
        "Leopard",
        "Wild Boar",
        "Striped Hyena",
    )


@pytest.mark.parametrize(
    ("common_name", "scientific_name", "expected"),
    [
        ("Leopard", "Panthera pardus", "Leopard"),
        ("Striped Hyena", "Hyaena hyaena", "Striped Hyena"),
        ("Wild Boar", "Sus scrofa", "Wild Boar"),
        ("Hyena", "", None),
        ("Spotted Hyena", "Crocuta crocuta", None),
        ("Domestic Pig", "Sus scrofa", None),
        ("Domestic Cattle", "Bos taurus", None),
        ("Monkey", "", None),
        ("Human", "", None),
        ("Bird", "", None),
        ("Domestic Goat", "Capra hircus", None),
    ],
)
def test_species_filter(common_name, scientific_name, expected):
    assert _canonical_species(common_name, scientific_name) == expected


def test_generic_hyena_is_not_reported_as_striped_hyena():
    assert _canonical_species("Hyena", "") is None


def test_other_animals_are_not_target_species():
    other_animals = [
        "Monkey",
        "Elephant",
        "Deer",
        "Cattle",
        "Goat",
        "Dog",
        "Bird",
        "Human",
    ]

    for animal in other_animals:
        assert _canonical_species(animal, "") is None
