"""Decisions must follow the evidence, not repeat it."""

from __future__ import annotations

from catalog_doctor.decisions import build_decisions


def test_decisions_have_three_parts(ctx, findings_list):
    decisions = build_decisions(ctx, findings_list)
    assert set(decisions) == {"fix_first", "discontinue", "merge"}


def test_same_rows_are_not_asked_to_be_fixed_twice(ctx, findings_list):
    decisions = build_decisions(ctx, findings_list)["fix_first"]
    titles = [decision["finding"] for decision in decisions["decisions"]]
    assert "Products with no category" in titles
    assert "Rows where every content field is empty at once" not in titles
    assert [folded["finding"] for folded in decisions["folded"]] == [
        "Rows where every content field is empty at once"
    ]


def test_fix_first_is_ordered_by_money(ctx, findings_list):
    decisions = build_decisions(ctx, findings_list)["fix_first"]["decisions"]
    money = [decision["revenue_at_risk_brl"] for decision in decisions]
    assert money == sorted(money, reverse=True)


def test_merge_keeps_the_id_with_the_sales(ctx, findings_list):
    merge = build_decisions(ctx, findings_list)["merge"]
    assert merge["groups"] == 2
    assert merge["products"] == 4
    for example in merge["examples"]:
        assert example["keep"]
        assert example["keep"] not in example["merge_ids"]


def test_discontinue_states_its_rule(ctx, findings_list):
    discontinue = build_decisions(ctx, findings_list)["discontinue"]
    assert discontinue["never_shipped"]["rule"].startswith("every order line")
    assert "days before" in discontinue["stale_single_sale"]["rule"]
    assert isinstance(discontinue["never_shipped"]["count"], int)
