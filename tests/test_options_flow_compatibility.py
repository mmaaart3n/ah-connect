"""Regression tests for the Home Assistant 2026.8 OptionsFlow API."""

from __future__ import annotations

import ast
from pathlib import Path


CONFIG_FLOW = Path(__file__).parents[1] / "custom_components" / "ah_connect" / "config_flow.py"


def test_options_flow_uses_core_owned_config_entry() -> None:
    """OptionsFlow must not receive or assign ConfigEntry manually."""
    tree = ast.parse(CONFIG_FLOW.read_text(encoding="utf-8"))

    options_class = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "AhConnectOptionsFlow"
    )
    init = next(
        node
        for node in options_class.body
        if isinstance(node, ast.FunctionDef) and node.name == "__init__"
    )

    assert len(init.args.args) == 1  # self only
    assert not any(
        isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Attribute)
            and target.attr == "config_entry"
            for target in node.targets
        )
        for node in ast.walk(init)
    )
