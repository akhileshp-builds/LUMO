import ReactMarkdown from "react-markdown";
import rehypeSanitize from "rehype-sanitize";
import remarkGfm from "remark-gfm";
import { CodeBlock } from "./CodeBlock";

function isSafeHref(href) {
  if (!href) return false;
  try {
    const parsed = new URL(href, "https://lumo.local");
    return ["http:", "https:", "mailto:"].includes(parsed.protocol);
  } catch {
    return false;
  }
}

export function MarkdownRenderer({ content = "" }) {
  return (
    <div className="space-y-3 text-sm leading-relaxed text-text-primary">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeSanitize]}
        components={{
          h1: ({ children }) => (
            <h1 className="mt-4 text-xl font-bold tracking-tight text-text-primary">{children}</h1>
          ),
          h2: ({ children }) => (
            <h2 className="mt-3 text-lg font-semibold tracking-tight text-text-primary">
              {children}
            </h2>
          ),
          h3: ({ children }) => (
            <h3 className="mt-2.5 text-base font-semibold text-text-primary">{children}</h3>
          ),
          h4: ({ children }) => (
            <h4 className="mt-2 text-sm font-semibold text-text-primary">{children}</h4>
          ),
          p: ({ children }) => <p className="leading-relaxed">{children}</p>,
          ul: ({ children }) => <ul className="list-disc space-y-1 pl-5">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal space-y-1 pl-5">{children}</ol>,
          li: ({ children }) => <li className="leading-relaxed">{children}</li>,
          blockquote: ({ children }) => (
            <blockquote className="border-l-4 border-accent/60 bg-bg-secondary/60 px-4 py-2 italic text-text-secondary">
              {children}
            </blockquote>
          ),
          table: ({ children }) => (
            <div className="lumo-scrollbar my-3 overflow-x-auto rounded-xl border border-border-subtle">
              <table className="w-full border-collapse text-left text-xs sm:text-sm">
                {children}
              </table>
            </div>
          ),
          thead: ({ children }) => (
            <thead className="bg-bg-secondary font-semibold text-text-primary">{children}</thead>
          ),
          th: ({ children }) => (
            <th className="border-b border-border-subtle px-3 py-2">{children}</th>
          ),
          td: ({ children }) => (
            <td className="border-b border-border-subtle px-3 py-2 text-text-secondary">
              {children}
            </td>
          ),
          a: ({ href, children }) =>
            isSafeHref(href) ? (
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-accent underline underline-offset-2 hover:text-accent-hover"
              >
                {children}
              </a>
            ) : (
              <span className="text-text-muted">{children}</span>
            ),
          pre: ({ children }) => <>{children}</>,
          code: ({ className, children, ...props }) => {
            const match = /language-(\w+)/.exec(className || "");
            const rawText = String(children).replace(/\n$/, "");
            const isBlock = Boolean(match) || rawText.includes("\n");

            if (isBlock) {
              return <CodeBlock language={match?.[1] || "text"} code={rawText} />;
            }

            return (
              <code
                className="rounded-md bg-bg-secondary px-1.5 py-0.5 font-mono text-[0.8125rem] text-text-primary"
                {...props}
              >
                {children}
              </code>
            );
          },
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
