"""These reference programs are trusted code authored in this repository, never user submissions."""

import subprocess
import sys
import pytest
from app.catalog import CATALOG
from app.judge import normalized, sql_case


@pytest.mark.parametrize("item", CATALOG, ids=lambda item: item["slug"])
def test_every_seed_fixture_against_reference(item):
    for case in item["tests"]:
        if item["kind"] == "sql":
            assert sql_case(item["reference"], case)["verdict"] == "ACCEPTED"
        else:
            result = subprocess.run(
                [sys.executable, "-I", "-c", item["reference"]],
                input=case["stdin"],
                text=True,
                capture_output=True,
                timeout=2,
            )
            assert result.returncode == 0, result.stderr
            assert normalized(result.stdout) == normalized(case["expected"])
