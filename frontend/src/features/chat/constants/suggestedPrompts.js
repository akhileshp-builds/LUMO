import { Code2, FileText, Lightbulb, Sparkles } from "lucide-react";

export const SUGGESTED_PROMPTS = [
  {
    id: "prompt-arch",
    icon: Sparkles,
    title: "Design a REST API contract",
    description: "Outline pagination, error envelopes, and versioning best practices.",
    prompt: "Help me design a clean, versioned REST API error envelope for a web platform.",
  },
  {
    id: "prompt-code",
    icon: Code2,
    title: "Refactor a React hook",
    description: "Review state management patterns and clean up side effects.",
    prompt: "Show an example of a clean custom React hook with cancellation and loading states.",
  },
  {
    id: "prompt-sql",
    icon: FileText,
    title: "Optimize PostgreSQL queries",
    description: "Compare B-tree vs composite indexes for timeline feeds.",
    prompt: "When should I use a composite index in PostgreSQL for user-scoped feeds?",
  },
  {
    id: "prompt-brainstorm",
    icon: Lightbulb,
    title: "Draft onboarding microcopy",
    description: "Write concise welcome messages and empty state copy.",
    prompt: "Draft clear, friendly onboarding copy for a developer-focused AI workspace.",
  },
];
