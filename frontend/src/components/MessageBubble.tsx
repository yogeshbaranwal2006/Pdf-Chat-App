import ReactMarkdown from "react-markdown";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";
import remarkGfm from "remark-gfm";
import { BookOpen, User as UserIcon } from "lucide-react";

import type { ChatMessage } from "@/lib/types";
import { cn } from "@/lib/utils";

export function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";

  return (
    <div className={cn("flex w-full gap-3", isUser ? "justify-end" : "justify-start")}>
      {!isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground">
          <BookOpen className="h-4 w-4" />
        </div>
      )}

      <div className={cn("max-w-[75%] rounded-lg px-4 py-3 text-sm", isUser ? "bg-primary text-primary-foreground" : "bg-muted")}>
        <div className="prose prose-sm dark:prose-invert max-w-none prose-p:my-1.5 prose-pre:my-2">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              code({ className, children, ...props }) {
                const match = /language-(\w+)/.exec(className || "");
                return match ? (
                  <SyntaxHighlighter style={oneDark as any} language={match[1]} PreTag="div">
                    {String(children).replace(/\n$/, "")}
                  </SyntaxHighlighter>
                ) : (
                  <code className={cn("rounded bg-black/10 px-1 py-0.5", className)} {...props}>
                    {children}
                  </code>
                );
              },
            }}
          >
            {message.content}
          </ReactMarkdown>
        </div>

        {message.sources && message.sources.length > 0 && (
          <div className="mt-3 border-t border-current/10 pt-2">
            <p className="mb-1 text-xs font-semibold uppercase tracking-wide opacity-70">Sources</p>
            <div className="flex flex-wrap gap-1.5">
              {message.sources.map((source, idx) => (
                <span
                  key={idx}
                  title={source.snippet}
                  className="cursor-help rounded-full bg-black/10 px-2 py-0.5 text-xs dark:bg-white/10"
                >
                  {source.pdf_name} · p.{source.page}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary">
          <UserIcon className="h-4 w-4" />
        </div>
      )}
    </div>
  );
}
