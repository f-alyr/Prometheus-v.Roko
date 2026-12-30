"""The pilot adds no learning: jumps must come from shared shapes and local evidence."""
import pytest

from micro_cognitive_engine.examples import category_pilot as cp


@pytest.fixture(scope="module")
def known():
    return cp.lessons(0)


def jumps(result):
    return [e for e in result["log"] if e["jump"]]


def test_transfer_needs_sources_and_unambiguous_evidence(known):
    assert jumps(cp.trial(0,"estable","sueno",known))
    assert not jumps(cp.trial(0,"estable","sin_fuentes",known))
    assert not jumps(cp.trial(0,"ambiguo","sueno",known))


def test_wrong_jump_recovers_the_trajectory_from_its_proof(known):
    first = jumps(cp.trial(0,"falso","sueno",known))[0]
    assert first["first"] is False and first["recovered"] is True


def test_visible_failure_only_inhibits_its_situation(known):
    late = cp.trial(0,"observable","sueno",known)["log"][cp.CHANGE:]
    assert all(e["jump"] and e["first"] for e in late if e["i"]<2)
    assert sum(e["jump"] for e in late if e["i"]>1)<sum(e["i"]>1 for e in late)


def test_trials_are_deterministic(known):
    assert cp.trial(0,"oculto","sueno",known)==cp.trial(0,"oculto","sueno",known)
