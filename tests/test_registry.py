import pytest

from submission_registry import DuplicateError, Registry, normalize


@pytest.fixture()
def registry(tmp_path):
    return Registry(tmp_path / "registry.jsonl")


def test_normalize_ignores_case_punctuation_and_spacing():
    assert normalize("Spring  Contest!") == normalize("spring contest")
    assert normalize("Café") == "cafe"


def test_record_and_reload(registry, tmp_path):
    registry.record("Spring Contest", organizer="City Hall", recorded_by="alice")
    reloaded = Registry(tmp_path / "registry.jsonl")
    assert len(reloaded) == 1
    assert reloaded.entries[0].name == "Spring Contest"
    assert reloaded.entries[0].recorded_by == "alice"


def test_exact_duplicate_is_refused(registry):
    registry.record("Spring Contest", organizer="City Hall")
    with pytest.raises(DuplicateError):
        registry.record("spring contest!", organizer="city hall")


def test_same_name_different_organizer_is_allowed(registry):
    registry.record("Spring Contest", organizer="City Hall")
    registry.record("Spring Contest", organizer="Library")
    assert len(registry) == 2


def test_check_reports_exact_and_similar(registry):
    registry.record("National Poetry Contest 2026", organizer="Arts Council")
    exact = registry.check("national poetry contest 2026", "arts council")
    assert exact["exact"] is not None

    similar = registry.check("National Poetry Contest 2027", "Arts Council")
    assert similar["exact"] is None
    assert similar["similar"], "near-identical name should be flagged"
    assert similar["similar"][0][1] >= 0.85


def test_check_clean_name(registry):
    registry.record("Spring Contest", organizer="City Hall")
    result = registry.check("Winter Marathon", "Sports Club")
    assert result["exact"] is None
    assert result["similar"] == []


def test_allow_duplicate_override(registry):
    registry.record("Spring Contest", organizer="City Hall")
    registry.record("Spring Contest", organizer="City Hall", allow_duplicate=True)
    assert len(registry) == 2


def test_search(registry):
    registry.record("Spring Contest", organizer="City Hall")
    registry.record("Winter Marathon", organizer="Sports Club")
    assert [e.name for e in registry.search("contest")] == ["Spring Contest"]
    assert [e.name for e in registry.search("sports")] == ["Winter Marathon"]
