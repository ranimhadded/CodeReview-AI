
import { useState } from "react";
import { Code2 } from "lucide-react";

import Header from "./components/Header";
import CodeEditor from "./components/CodeEditor";
import ReviewResults from "./components/ReviewResults";

import { reviewCode } from "./services/reviewApi";

import type {
  ReviewResponse,
  SupportedLanguage,
} from "./types/review";

import "./App.css";

const initialCode = `def get_user(user_id):
    query = "SELECT * FROM users WHERE id = " + user_id
    return query`;

function App() {
  const [code, setCode] = useState(initialCode);
  const [language, setLanguage] =
    useState<SupportedLanguage>("python");

  const [result, setResult] =
    useState<ReviewResponse | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleReview = async () => {
    if (!code.trim()) {
      setError("Please enter some source code.");
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await reviewCode({
        code,
        language,
      });

      setResult(response);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "An unexpected error occurred."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-shell">
      <Header />

      <main className="main-content">
        <section className="hero-section">
          <div className="hero-label">
            <span className="hero-dot" />
            AI CODE INTELLIGENCE
          </div>

          <h1>
            Write better code.
            <br />
            <span>Ship with confidence.</span>
          </h1>

          <p>
            Analyze your source code with AI.
            Detect potential bugs, security risks,
            and quality issues in seconds.
          </p>
        </section>

        <div className="workspace-heading">
          <div>
            <h2>Code review workspace</h2>
            <p>Paste your code and let AI analyze it.</p>
          </div>

          <div className="workspace-badge">
            <Code2 size={15} />
            Gemini powered
          </div>
        </div>

        <div className="workspace-grid">
          <CodeEditor
            code={code}
            language={language}
            onCodeChange={setCode}
            onLanguageChange={setLanguage}
            onReview={handleReview}
            loading={loading}
          />

          <ReviewResults
            result={result}
            loading={loading}
            error={error}
          />
        </div>

        <footer className="app-footer">
          <span>CodeReview AI · Built with React, FastAPI & Gemini</span>
          <a
            href="https://github.com"
            target="_blank"
            rel="noreferrer"
          >
          
            GitHub
          </a>
        </footer>
      </main>
    </div>
  );
}

export default App;
