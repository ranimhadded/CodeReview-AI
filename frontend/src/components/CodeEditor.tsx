
import { FileCode2, RotateCcw } from "lucide-react";
import type { SupportedLanguage } from "../types/review";

interface CodeEditorProps {
  code: string;
  language: SupportedLanguage;
  onCodeChange: (code: string) => void;
  onLanguageChange: (language: SupportedLanguage) => void;
  onReview: () => void;
  loading: boolean;
}

const languages: { value: SupportedLanguage; label: string }[] = [
  { value: "python", label: "Python" },
  { value: "javascript", label: "JavaScript" },
  { value: "typescript", label: "TypeScript" },
  { value: "java", label: "Java" },
  { value: "c", label: "C" },
  { value: "cpp", label: "C++" },
  { value: "csharp", label: "C#" },
  { value: "go", label: "Go" },
  { value: "php", label: "PHP" },
  { value: "ruby", label: "Ruby" },
  { value: "rust", label: "Rust" },
];

export default function CodeEditor({
  code,
  language,
  onCodeChange,
  onLanguageChange,
  onReview,
  loading,
}: CodeEditorProps) {
  const resetCode = () => onCodeChange("");

  return (
    <section className="editor-panel panel">
      <div className="panel-heading">
        <div>
          <div className="section-title">
            <FileCode2 size={19} />
            <h2>Source code</h2>
          </div>
          <p>Submit your code for an AI-powered review.</p>
        </div>

        <button
          className="icon-button"
          onClick={resetCode}
          disabled={loading || !code}
          title="Clear code"
          aria-label="Clear code"
        >
          <RotateCcw size={17} />
        </button>
      </div>

      <div className="editor-toolbar">
        <label htmlFor="language">Language</label>

        <select
          id="language"
          value={language}
          onChange={(event) =>
            onLanguageChange(event.target.value as SupportedLanguage)
          }
          disabled={loading}
        >
          {languages.map((item) => (
            <option key={item.value} value={item.value}>
              {item.label}
            </option>
          ))}
        </select>

        <span className="editor-status">
          <span className="status-dot" />
          Ready
        </span>
      </div>

      <div className="code-area">
        <div className="line-numbers" aria-hidden="true">
          {Array.from(
            { length: Math.max(code.split("\n").length, 1) },
            (_, index) => (
              <span key={index}>{index + 1}</span>
            )
          )}
        </div>

        <textarea
          value={code}
          onChange={(event) => onCodeChange(event.target.value)}
          placeholder="Paste your source code here..."
          spellCheck={false}
          disabled={loading}
          aria-label="Source code"
        />
      </div>

      <div className="editor-footer">
        <span>{code.length.toLocaleString()} / 20,000 characters</span>

        <button
          className="review-button"
          onClick={onReview}
          disabled={loading || !code.trim() || code.length > 20000}
        >
          {loading ? "Analyzing..." : "Review code"}
        </button>
      </div>
    </section>
  );
}
