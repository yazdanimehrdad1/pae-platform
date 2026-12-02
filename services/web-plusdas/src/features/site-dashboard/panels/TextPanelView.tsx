import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import type { TextPanel } from "@/api/types/siteDashboards";
import { PanelMessage } from "./PanelMessage";

// Markdown notes (GitHub flavour). react-markdown never renders raw HTML; links open in a new tab.
const components: Components = {
  p: ({ children }) => <p className="my-1.5 first:mt-0 last:mb-0">{children}</p>,
  ul: ({ children }) => <ul className="my-1.5 list-disc space-y-0.5 pl-5">{children}</ul>,
  ol: ({ children }) => <ol className="my-1.5 list-decimal space-y-0.5 pl-5">{children}</ol>,
  strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
  h1: ({ children }) => <h3 className="mb-1.5 mt-2 text-lg font-semibold first:mt-0">{children}</h3>,
  h2: ({ children }) => <h4 className="mb-1.5 mt-2 text-base font-semibold first:mt-0">{children}</h4>,
  h3: ({ children }) => <h5 className="mb-1 mt-2 font-semibold first:mt-0">{children}</h5>,
  code: ({ children }) => <code className="rounded bg-muted px-1 py-0.5 font-mono text-xs">{children}</code>,
  a: ({ children, href }) => (
    <a href={href} target="_blank" rel="noreferrer noopener" className="text-primary underline underline-offset-2">{children}</a>
  ),
  table: ({ children }) => (
    <div className="my-2 overflow-x-auto">
      <table className="w-full border-collapse text-xs">{children}</table>
    </div>
  ),
  th: ({ children, style }) => <th style={style} className="border-b px-2 py-1 text-left font-semibold">{children}</th>,
  td: ({ children, style }) => <td style={style} className="border-b border-border/50 px-2 py-1">{children}</td>,
};

export function TextPanelView({ panel }: { panel: TextPanel }) {
  if (!panel.body?.trim()) return <PanelMessage>No text yet.</PanelMessage>;
  return (
    <div className="h-full overflow-auto text-sm">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>{panel.body}</ReactMarkdown>
    </div>
  );
}
