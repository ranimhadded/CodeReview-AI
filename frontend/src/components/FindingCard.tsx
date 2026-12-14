
import {
  AlertCircle,
  AlertTriangle,
  Info,
  Lightbulb,
  ShieldAlert,
} from "lucide-react";

import type { Finding } from "../types/review";

interface FindingCardProps {
  finding: Finding;
}

const severityIcons = {
  critical: ShieldAlert,
  high: AlertTriangle,
  medium: AlertCircle,
  low: Info,
  info: Info,
};

export default function FindingCard({
  finding,
}: FindingCardProps) {
  const SeverityIcon = severityIcons[finding.severity];

  return (
    <article className="finding-card">
      <div className="finding-top">
        <div className={`severity-icon ${finding.severity}`}>
          <SeverityIcon size={18} />
        </div>

        <div className="finding-heading">
          <h3>{finding.title}</h3>

          <div className="finding-meta">
            <span className={`severity-badge ${finding.severity}`}>
              {finding.severity}
            </span>

            {finding.line !== null && (
              <span className="line-reference">
                Line {finding.line}
              </span>
            )}
          </div>
        </div>
      </div>

      <p className="finding-description">
        {finding.description}
      </p>

      <div className="suggestion">
        <div className="suggestion-heading">
          <Lightbulb size={16} />
          Suggested improvement
        </div>

        <p>{finding.suggestion}</p>
      </div>
    </article>
  );
}
