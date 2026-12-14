
import asyncio

from app.schemas.review import ReviewRequest
from app.services.groq_service import analyze_code_with_groq


async def main():
    sample_code = """
def calculate_average(numbers):
    return sum(numbers) / len(numbers)
"""

    request = ReviewRequest(
        code=sample_code,
        language="python",
    )

    try:
        result = await analyze_code_with_groq(request)

        print("\n===== GROQ ANALYSIS =====")
        print("Summary:", result.summary)

        print("\nFindings:")

        for finding in result.findings:
            print(f"\nSeverity: {finding.severity}")
            print(f"Title: {finding.title}")
            print(f"Line: {finding.line}")
            print(f"Description: {finding.description}")
            print(f"Suggestion: {finding.suggestion}")

    except Exception as error:
        print("\nGroq test failed:")
        print(error)


if __name__ == "__main__":
    asyncio.run(main())
