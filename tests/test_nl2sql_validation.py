import pytest
from src.copilot.nl2sql import validate_sql


def test_allows_select():
    sql = validate_sql("SELECT provider_name, COUNT(*) FROM fact_claims GROUP BY 1")
    assert sql.upper().startswith("SELECT")


def test_blocks_dml():
    with pytest.raises(ValueError):
        validate_sql("DELETE FROM fact_claims")
