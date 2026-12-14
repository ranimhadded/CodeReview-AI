
import type {
  ReviewRequest,
  ReviewResponse,
} from "../types/review";

const API_URL = "http://127.0.0.1:8000";

export async function reviewCode(
  request: ReviewRequest
): Promise<ReviewResponse> {
  const response = await fetch(`${API_URL}/api/review`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => null);

    const message =
      errorData?.detail ??
      `Request failed with status ${response.status}`;

    throw new Error(
      typeof message === "string"
        ? message
        : "Invalid review request."
    );
  }

  return response.json() as Promise<ReviewResponse>;
}
