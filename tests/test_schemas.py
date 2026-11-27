import pytest
from pydantic import ValidationError

from src.schemas import MonetaryPolicyStatement, MPCDecision


def decision(month, kind, bps, rate):
    return dict(meeting_month=month, decision=kind, change_bps=bps,
                cbr_after_pct=rate, source_page=6)


def statement(decisions):
    return dict(statement_number=58, period_end_month="2026-06", decisions=decisions,
                overall_inflation_end_pct=6.4, inflation_source_page=6)


def test_valid_statement_passes():
    MonetaryPolicyStatement(**statement([
        decision("2026-02", "lowered", -25, 8.75),
        decision("2026-04", "retained", 0, 8.75),
    ]))


def test_retained_with_change_fails():
    with pytest.raises(ValidationError):
        MPCDecision(**decision("2026-04", "retained", -25, 8.75))


def test_broken_rate_chain_fails():
    with pytest.raises(ValidationError):
        MonetaryPolicyStatement(**statement([
            decision("2026-02", "lowered", -25, 8.75),
            decision("2026-04", "lowered", -25, 8.75),  # should be 8.50
        ]))