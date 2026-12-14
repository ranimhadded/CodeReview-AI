
from unittest.mock import AsyncMock, patch

import pytest

from app.schemas.review import Finding, ReviewRequest

from app.services.review_service import (
    _findings_are_similar,
    _deduplicate_findings,
    review_code,
)


# ==========================================
# Test Helpers
# ==========================================

def make_finding(
    title,
    line,
    source="groq",
    description="",
    severity="medium",
    rule_id=None,
):
    return {
        "title": title,
        "description": description,
        "line": line,
        "source": source,
        "severity": severity,
        "confidence": 0.8,
        "suggestion": "Review and fix the issue.",
        "rule_id": rule_id,
    }


def make_request():
    return ReviewRequest(
        code="def calculate_total(items):\n    return sum(items)",
        language="python",
    )


def make_groq_result(findings=None):
    return type(
        "GroqResult",
        (),
        {
            "findings": [
                Finding.model_validate(finding)
                for finding in (findings or [])
            ]
        },
    )()

def make_sonar_result(findings=None):
    return {
        "success": True,
        "findings": findings or [],
    }


# ==========================================
# Finding Similarity Tests
# ==========================================

def test_same_issue_same_line_is_merged():

    groq = make_finding(
        title="Unused variable",
        line=2,
        source="groq",
        description="The variable is assigned but never used.",
    )

    sonar = make_finding(
        title='Remove the unused local variable "temp_value".',
        line=2,
        source="sonarqube",
        description="Detected by rule python:S1481.",
        rule_id="python:S1481",
    )

    assert _findings_are_similar(groq, sonar)


def test_same_issue_different_lines_is_not_merged():

    first = make_finding(
        title="Unused variable",
        line=2,
        description="The variable is never referenced.",
    )

    second = make_finding(
        title="Unused variable",
        line=5,
        source="sonarqube",
        description="The variable is never referenced.",
    )

    assert not _findings_are_similar(first, second)


def test_different_issue_same_line_is_not_merged():

    unused_variable = make_finding(
        title="Unused variable",
        line=3,
        description="The variable is never referenced.",
    )

    division_by_zero = make_finding(
        title="Division by zero",
        line=3,
        source="sonarqube",
        description="A division operation may use zero.",
    )

    assert not _findings_are_similar(
        unused_variable,
        division_by_zero,
    )


# ==========================================
# Deduplication Tests
# ==========================================

def test_duplicate_sources_become_both():

    groq = make_finding(
        title="Unused variable",
        line=2,
        source="groq",
        description="The variable is assigned but never used.",
    )

    sonar = make_finding(
        title='Remove the unused local variable "temp_value".',
        line=2,
        source="sonarqube",
        description="Detected by rule python:S1481.",
        rule_id="python:S1481",
    )

    findings, duplicate_count = _deduplicate_findings(
        [groq, sonar]
    )

    assert len(findings) == 1
    assert duplicate_count == 1
    assert findings[0]["source"] == "both"
    assert findings[0]["rule_id"] == "python:S1481"


def test_different_issue_types_remain_separate():

    unused_variable = make_finding(
        title="Unused variable",
        line=2,
        description="The variable is never used.",
    )

    division_by_zero = make_finding(
        title="Division by zero",
        line=3,
        source="sonarqube",
        description="Division operation may use zero.",
    )

    findings, duplicate_count = _deduplicate_findings(
        [unused_variable, division_by_zero]
    )

    assert len(findings) == 2
    assert duplicate_count == 0


def test_sonar_rule_id_is_preserved():

    groq = make_finding(
        title="Unused variable",
        line=2,
        description="The variable is never used.",
    )

    sonar = make_finding(
        title='Remove the unused local variable "temp_value".',
        line=2,
        source="sonarqube",
        description="Detected by SonarQube.",
        rule_id="python:S1481",
    )

    findings, _ = _deduplicate_findings([groq, sonar])

    assert findings[0]["rule_id"] == "python:S1481"


# ==========================================
# Review Orchestration Tests
# ==========================================

@pytest.mark.asyncio
async def test_both_engines_succeed():

    groq_finding = make_finding(
        title="Unused variable",
        line=2,
        description="The variable is never used.",
    )

    sonar_finding = make_finding(
        title='Remove the unused local variable "temp_value".',
        line=2,
        source="sonarqube",
        description="Detected by python:S1481.",
        rule_id="python:S1481",
    )

    with (
        patch(
            "app.services.review_service.analyze_code_with_groq",
            new_callable=AsyncMock,
            return_value=make_groq_result([groq_finding]),
        ),
        patch(
            "app.services.review_service.run_sonarqube_scan",
            new_callable=AsyncMock,
            return_value=make_sonar_result([sonar_finding]),
        ),
    ):

        result = await review_code(make_request())

    assert result.analysis_metadata.groq_success is True
    assert result.analysis_metadata.sonarqube_success is True
    assert result.analysis_metadata.total_findings_count == 1
    assert result.analysis_metadata.duplicate_findings_removed == 1
    assert result.findings[0].source == "both"


@pytest.mark.asyncio
async def test_groq_succeeds_sonarqube_fails():

    groq_finding = make_finding(
        title="Division by zero",
        line=2,
        description="Possible division by zero.",
    )

    with (
        patch(
            "app.services.review_service.analyze_code_with_groq",
            new_callable=AsyncMock,
            return_value=make_groq_result([groq_finding]),
        ),
        patch(
            "app.services.review_service.run_sonarqube_scan",
            new_callable=AsyncMock,
            side_effect=RuntimeError("SonarQube unavailable"),
        ),
    ):

        result = await review_code(make_request())

    assert result.analysis_metadata.groq_success is True
    assert result.analysis_metadata.sonarqube_success is False
    assert result.analysis_metadata.total_findings_count == 1
    assert "Partial analysis" in result.summary


@pytest.mark.asyncio
async def test_sonarqube_succeeds_groq_fails():

    sonar_finding = make_finding(
        title="Unused variable",
        line=2,
        source="sonarqube",
        description="Detected by python:S1481.",
        rule_id="python:S1481",
    )

    with (
        patch(
            "app.services.review_service.analyze_code_with_groq",
            new_callable=AsyncMock,
            side_effect=RuntimeError("Groq unavailable"),
        ),
        patch(
            "app.services.review_service.run_sonarqube_scan",
            new_callable=AsyncMock,
            return_value=make_sonar_result([sonar_finding]),
        ),
    ):

        result = await review_code(make_request())

    assert result.analysis_metadata.groq_success is False
    assert result.analysis_metadata.sonarqube_success is True
    assert result.analysis_metadata.total_findings_count == 1
    assert "Partial analysis" in result.summary


@pytest.mark.asyncio
async def test_both_engines_fail():

    with (
        patch(
            "app.services.review_service.analyze_code_with_groq",
            new_callable=AsyncMock,
            side_effect=RuntimeError("Groq unavailable"),
        ),
        patch(
            "app.services.review_service.run_sonarqube_scan",
            new_callable=AsyncMock,
            side_effect=RuntimeError("SonarQube unavailable"),
        ),
    ):

        with pytest.raises(
            RuntimeError,
            match="Both analysis engines failed",
        ):
            await review_code(make_request())
