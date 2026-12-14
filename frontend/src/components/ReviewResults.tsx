
import {
  CheckCircle2,
  ClipboardList,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import type { ReviewResponse } from "../types/review";
import FindingCard from "./FindingCard";

interface ReviewResultsProps {
  result: ReviewResponse | null;
  loading: boolean;
  error: string | null;
}

export default function ReviewResults({
  result,
  loading,
  error,
}: ReviewResultsProps) {
  if (loading) {
    return (
      <section className="results-panel panel">
        <div className="empty-state">
          <div className="loading-icon">
            <Search size={28} />
          </div>
          <h2>Analyzing your code...</h2>
          <p>Gemini is examining your source code for potential issues.</p>
          <div className="loading-bar">
            <span />
          </div>
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="results-panel panel">
        <div className="empty-state error-state">
          <ShieldCheck size={36} />
          <h2>Review unsuccessful</h2>
          <p>{error}</p>
        </div>
      </section>
    );
  }

  if (!result) {
    return (
      <section className="results-panel panel">
        <div className="empty-state">
          <div className="empty-icon">
            <ClipboardList size={30} />
          </div>
          <h2>Ready to review</h2>
          <p>
            Submit your source code to receive an AI-powered
            analysis with actionable recommendations.
          </p>
          <div className="empty-features">
            <span><ShieldCheck size={15} /> Security</span>
            <span><Sparkles size={15} /> Code quality</span>
            <span><Search size={15} /> Bug detection</span>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="results-panel panel">
      <div className="panel-heading">
        <div>
          <div className="section-title">
            <Sparkles size={19} />
            <h2>Review results</h2>
          </div>
          <p>AI-generated findings and recommendations.</p>
        </div>

        <span className="result-count">
          {result.findings.length} findings
        </span>
      </div>

      <div className="review-summary">
        <div className="summary-icon">
          <CheckCircle2 size={20} />
        </div>
        <div>
          <h3>Review summary</h3>
          <p>{result.summary}</p>
        </div>
      </div>

      {result.findings.length === 0 ? (
        <div className="no-findings">
          <CheckCircle2 size={32} />
          <h3>No issues identified</h3>
          <p>
            The AI did not identify any significant issues
            in the submitted code.
          </p>
        </div>
      ) : (
        <div className="findings-list">
          {result.findings.map((finding, index) => (
            <FindingCard
              key={`${finding.title}-${index}`}
              finding={finding}
            />
          ))}
        </div>
      )}

      <p className="results-disclaimer">
        AI-generated suggestions should be reviewed by a developer
        before being applied.
      </p>
    </section>
  );
}
