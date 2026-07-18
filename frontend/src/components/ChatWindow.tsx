import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Send, Square } from "lucide-react";

import { MessageBubble } from "@/components/MessageBubble";
import { Button } from "@/components/ui/button";
import { useChatDetail } from "@/hooks/useChats";
import { useStreamingChat } from "@/hooks/useStreamingChat";
import type { ChatMessage } from "@/lib/types";

export function ChatWindow({ chatId }: { chatId: string }) {
  const { data: chat } = useChatDetail(chatId);
  const queryClient = useQueryClient();
  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  const { isStreaming, streamedText, sendMessage, cancelStream } = useStreamingChat(chatId, () => {
    queryClient.invalidateQueries({ queryKey: ["chats", chatId] });
    queryClient.invalidateQueries({ queryKey: ["chats"] });
  });

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [chat?.messages, streamedText]);

  const handleSend = () => {
    if (!input.trim() || isStreaming) return;
    const content = input.trim();
    setInput("");
    sendMessage(content);
  };

  const noPdfsAttached = !chat?.pdf_ids || chat.pdf_ids.length === 0;

  return (
    <div className="flex h-full flex-col">
      <div ref={scrollRef} className="flex-1 space-y-4 overflow-y-auto p-4">
        {chat?.messages.length === 0 && !isStreaming && (
          <div className="flex h-full items-center justify-center text-center text-sm text-muted-foreground">
            {noPdfsAttached
              ? "Attach at least one PDF to this chat to start asking questions."
              : "Ask anything about your attached PDFs to get started."}
          </div>
        )}

        {chat?.messages.map((message: ChatMessage) => <MessageBubble key={message.id} message={message} />)}

        {isStreaming && (
          <MessageBubble
            message={{
              id: "streaming",
              role: "assistant",
              content: streamedText || "…",
              created_at: new Date().toISOString(),
            }}
          />
        )}
      </div>

      <div className="border-t p-4">
        <div className="flex items-end gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
            placeholder={noPdfsAttached ? "Attach a PDF first…" : "Ask a question about your PDFs…"}
            disabled={noPdfsAttached}
            rows={1}
            className="max-h-40 flex-1 resize-none rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
          />
          {isStreaming ? (
            <Button variant="destructive" size="icon" onClick={cancelStream}>
              <Square className="h-4 w-4" />
            </Button>
          ) : (
            <Button size="icon" onClick={handleSend} disabled={noPdfsAttached || !input.trim()}>
              <Send className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
