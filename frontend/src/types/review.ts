
export type SupportedLanguage =
  | "python"
  | "javascript"
  | "typescript"
  | "java"
  | "c"
  | "cpp"
  | "csharp"
  | "go"
  | "php"
  | "ruby"
  | "rust";

export type Severity =
  | "critical"
  | "high"
  | "medium"
  | "low"
  | "info";

export interface ReviewRequest {
  code: string;
  language: SupportedLanguage;
}

export interface Finding {
  severity: Severity;
  title: string;
  description: string;
  line: number | null;
  suggestion: string;
}

export interface ReviewResponse {
  summary: string;
  findings: Finding[];
  language: SupportedLanguage;
}
