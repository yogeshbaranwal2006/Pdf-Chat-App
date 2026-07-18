import { useCallback, useRef, useState } from "react";
import { toast } from "sonner";

import { API_BASE_URL, tokenStorage } from "@/lib/axios";
import type { SourceCitation } from "@/lib/types";

interface StreamState {
  isStreaming: boolean;
  streamedText: string;
  sources: SourceCitation[] | null;
}

export function useStreamingChat(chatId: string | undefined, onComplete: () => void) {
  const [state, setState] = useState<StreamState>({ isStreaming: false, streamedText: "", sources: null });
  const abortRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(
    async (content: string) => {
      if (!chatId) return;

      setState({ isStreaming: true, streamedText: "", sources: null });
      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const response = await fetch(`${API_BASE_URL}/chats/${chatId}/messages/stream`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${tokenStorage.getAccess()}`,
          },
          body: JSON.stringify({ content }),
          signal: controller.signal,
        });

        if (!response.ok || !response.body) {
          throw new Error("Failed to reach the chat stream");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let fullText = "";
        let sources: SourceCitation[] | null = null;

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const events = buffer.split("\n\n");
          buffer = events.pop() || "";

          for (const rawEvent of events) {
            const line = rawEvent.replace(/^data: /, "").trim();
            if (!line || line === "{}") continue;

            const sourceMarkerIndex = line.indexOf("[[SOURCES]]");
            if (sourceMarkerIndex !== -1) {
              const beforeMarker = line.slice(0, sourceMarkerIndex);
              const jsonPart = line.slice(sourceMarkerIndex + "[[SOURCES]]".length);
              fullText += beforeMarker;
              try {
                sources = JSON.parse(jsonPart);
              } catch {
                sources = null;
              }
            } else {
              fullText += line;
            }
            setState({ isStreaming: true, streamedText: fullText, sources });
          }
        }

        setState({ isStreaming: false, streamedText: fullText, sources });
        onComplete();
      } catch (error) {
        if ((error as Error).name !== "AbortError") {
          toast.error("Something went wrong while streaming the response");
        }
        setState({ isStreaming: false, streamedText: "", sources: null });
      }
    },
    [chatId, onComplete]
  );

  const cancelStream = useCallback(() => {
    abortRef.current?.abort();
    setState({ isStreaming: false, streamedText: "", sources: null });
  }, []);

  return { ...state, sendMessage, cancelStream };
}
