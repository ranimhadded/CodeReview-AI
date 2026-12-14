import { Code2, ShieldCheck } from "lucide-react";

export default function Header() {
  return (
    <header className="app-header">
      <div className="brand">
        <div className="brand-icon">
          <Code2 size={23} />
        </div>

        <div>
          <h1>
            CodeReview<span>AI</span>
          </h1>
          <p>Intelligent code analysis</p>
        </div>
      </div>

      <div className="header-right">
        <div className="security-label">
          <ShieldCheck size={15} />
          AI-powered review
        </div>

        <a
          className="github-link"
          href="https://github.com"
          target="_blank"
          rel="noreferrer"
          aria-label="GitHub"
        >
          GitHub
        </a>
      </div>
    </header>
  );
}