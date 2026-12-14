
import asyncio
import re

from difflib import SequenceMatcher

from app.schemas.review import (
    ReviewRequest,
    ReviewResponse,
    AnalysisMetadata,
)

from app.services.groq_service import analyze_code_with_groq
from app.services.sonarqube_service import run_sonarqube_scan


# ==========================================
# Finding Similarity
# ==========================================

def _normalize_text(value: str) -> str:
    """Normalize text for comparison."""

    value = value.lower()
    value = re.sub(r"[^a-z0-9\s_]", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def _extract_keywords(finding: dict) -> set[str]:
    """Extract meaningful keywords from a finding."""

    text = " ".join([
        finding.get("title", ""),
        finding.get("description", ""),
    ])

    words = re.findall(r"[a-z0-9_]+", text.lower())

    stop_words = {
        "the", "a", "an", "is", "are", "was", "were",
        "and", "or", "to", "of", "in", "on", "for",
        "with", "this", "that", "it", "if", "when",
        "code", "issue", "possible", "potential",
        "detected", "function", "should", "remove",
        "unused", "local", "variable",
    }

    return {
        word for word in words
        if word not in stop_words and len(word) > 2
    }


def _extract_issue_concepts(finding: dict) -> set[str]:
    """Extract concepts that describe the underlying issue."""

    text = _normalize_text(
        finding.get("title", "") + " " +
        finding.get("description", "")
    )

    concepts = set()

    concept_patterns = {
        "unused_variable": [
            r"\bunused\b",
            r"\bnever referenced\b",
            r"\bnever used\b",
            r"\bnot used\b",
            r"\bnot referenced\b",
        ],
        "division_by_zero": [
            r"\bdivision by zero\b",
            r"\bdivide by zero\b",
            r"\bzero division\b",
        ],
        "null_reference": [
            r"\bnull\b",
            r"\bnone\b",
            r"\bnull reference\b",
            r"\bnone reference\b",
        ],
        "sql_injection": [
            r"\bsql injection\b",
            r"\bsql query\b",
        ],
        "hardcoded_secret": [
            r"\bhardcoded password\b",
            r"\bhardcoded secret\b",
            r"\bexposed credential\b",
        ],
    }

    for concept, patterns in concept_patterns.items():
        if any(
            re.search(pattern, text)
            for pattern in patterns
        ):
            concepts.add(concept)

    return concepts


def _findings_are_similar(
    first: dict,
    second: dict,
) -> bool:
    """Determine whether two findings describe the same issue."""

    first_line = first.get("line")
    second_line = second.get("line")

    first_title = _normalize_text(
        first.get("title", "")
    )

    second_title = _normalize_text(
        second.get("title", "")
    )

    # Exact same line and title.
    if (
        first_line is not None
        and first_line == second_line
        and first_title == second_title
    ):
        return True

    # Different source engines reporting the same
    # recognized issue concept on the same line.
    first_source = first.get("source")
    second_source = second.get("source")

    first_concepts = _extract_issue_concepts(first)
    second_concepts = _extract_issue_concepts(second)

    if (
        first_source != second_source
        and first_line is not None
        and first_line == second_line
        and first_concepts
        and first_concepts.intersection(second_concepts)
    ):
        return True

    # Do not merge findings far apart in the source.
    if (
        first_line is not None
        and second_line is not None
        and abs(first_line - second_line) > 1
    ):
        return False

    # Compare title similarity.
    title_similarity = SequenceMatcher(
        None,
        first_title,
        second_title
    ).ratio()

    if title_similarity >= 0.85:
        return True

    # Compare meaningful keywords.
    first_keywords = _extract_keywords(first)
    second_keywords = _extract_keywords(second)

    if not first_keywords or not second_keywords:
        return False

    intersection = first_keywords & second_keywords
    union = first_keywords | second_keywords

    keyword_similarity = len(intersection) / len(union)

    return (
        keyword_similarity >= 0.65
        and (
            first_line is None
            or second_line is None
            or abs(first_line - second_line) <= 1
        )
    )


# ==========================================
# Finding Deduplication
# ==========================================

def _deduplicate_findings(
    findings: list[dict],
) -> tuple[list[dict], int]:

    unique_findings = []
    duplicate_count = 0

    severity_priority = {
        "critical": 5,
        "high": 4,
        "medium": 3,
        "low": 2,
        "info": 1,
    }

    for finding in findings:

        duplicate = None

        for existing in unique_findings:

            if _findings_are_similar(existing, finding):
                duplicate = existing
                break

        if duplicate is None:
            unique_findings.append(finding.copy())
            continue

        duplicate_count += 1

        # Preserve both analysis sources.
        existing_source = duplicate.get("source", "groq")
        new_source = finding.get("source", "groq")

        if existing_source != new_source:
            duplicate["source"] = "both"

        # Keep the highest confidence value.
        duplicate["confidence"] = max(
            duplicate.get("confidence", 0.8),
            finding.get("confidence", 0.8)
        )

        # Preserve the more severe classification.
        existing_severity = duplicate.get("severity", "info")
        new_severity = finding.get("severity", "info")

        if severity_priority.get(new_severity, 0) > severity_priority.get(
            existing_severity, 0
        ):
            duplicate["severity"] = new_severity

        # Preserve SonarQube rule information.
        if not duplicate.get("rule_id") and finding.get("rule_id"):
            duplicate["rule_id"] = finding["rule_id"]

        # Prefer SonarQube's precise rule title and description.
        if new_source == "sonarqube":
            duplicate["title"] = finding.get(
                "title",
                duplicate.get("title", "")
            )
            duplicate["description"] = finding.get(
                "description",
                duplicate.get("description", "")
            )

    return unique_findings, duplicate_count


# ==========================================
# Main Review Orchestration
# ==========================================

async def review_code(
    request: ReviewRequest,
) -> ReviewResponse:

    groq_task = analyze_code_with_groq(request)

    sonar_task = run_sonarqube_scan(
        request.code,
        request.language
    )

    groq_result, sonar_result = await asyncio.gather(
        groq_task,
        sonar_task,
        return_exceptions=True
    )

    groq_success = not isinstance(groq_result, Exception)
    sonarqube_success = not isinstance(sonar_result, Exception)

    if not groq_success and not sonarqube_success:
        raise RuntimeError(
            "Both analysis engines failed. "
            f"Groq: {groq_result}. "
            f"SonarQube: {sonar_result}."
        )

    # Collect Groq findings.
    groq_findings = []

    if groq_success:
        groq_findings = [
            finding.model_dump()
            for finding in groq_result.findings
        ]

    # Collect SonarQube findings.
    sonar_findings = []

    if sonarqube_success:
        sonar_findings = sonar_result.get("findings", [])

    # Combine findings.
    combined_findings = groq_findings + sonar_findings

    # Correlate and deduplicate findings.
    unique_findings, duplicate_count = _deduplicate_findings(
        combined_findings
    )

    # Build summary.
    if groq_success and sonarqube_success:
        summary = (
            "Combined analysis completed successfully. "
            f"Groq detected {len(groq_findings)} finding(s), "
            f"while SonarQube detected {len(sonar_findings)} "
            f"finding(s). {duplicate_count} duplicate finding(s) "
            "removed."
        )

    elif groq_success:
        summary = (
            "Partial analysis: Groq completed successfully, "
            "but SonarQube analysis was unavailable."
        )

    else:
        summary = (
            "Partial analysis: SonarQube completed successfully, "
            "but Groq analysis was unavailable."
        )

    # Build metadata.
    metadata = AnalysisMetadata(
        groq_success=groq_success,
        sonarqube_success=sonarqube_success,
        groq_findings_count=len(groq_findings),
        sonarqube_findings_count=len(sonar_findings),
        total_findings_count=len(unique_findings),
        duplicate_findings_removed=duplicate_count,
    )

    return ReviewResponse(
        summary=summary,
        findings=unique_findings,
        language=request.language,
        analysis_metadata=metadata,
    )
