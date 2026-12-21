import type { ChatRequest, Question } from "../types/api";
import { errorFromResponse } from "./api";

export interface SseCallbacks {
  onQuestion?: (q: Question) => void;
  onToken?: (delta: string) => void;
  onError?: (err: { message: string; fallback_used: boolean }) => void;
  onDone?: (info: { source: string }) => void;
}

/**
 * Fetch-based POST SSE client with AbortController support.
 * Parses standard `event:` + `data:` blocks cleanly across chunk boundaries.
 */
export async function streamTutorChat(
  payload: ChatRequest,
  callbacks: SseCallbacks,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch("/api/chat", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });

  if (!response.ok) {
    const err = await errorFromResponse(response);
    if (err.status === 401 && err.message === "Authentication required.") {
      window.dispatchEvent(new CustomEvent("brightspark:unauthenticated"));
    }
    throw err;
  }
  if (!response.body) {
    throw new Error("The tutor did not send a reply.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  const dispatchBlock = (rawBlock: string) => {
    const lines = rawBlock.split("\n");
    let eventName = "message";
    const dataLines: string[] = [];

    for (const line of lines) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trim());
      }
    }

    if (dataLines.length === 0) return;
    const dataStr = dataLines.join("\n");
    try {
      const parsed = JSON.parse(dataStr);
      if (eventName === "question") {
        callbacks.onQuestion?.(parsed as Question);
      } else if (eventName === "tutor_token") {
        callbacks.onToken?.(String(parsed.delta ?? ""));
      } else if (eventName === "error") {
        callbacks.onError?.(parsed);
      } else if (eventName === "done") {
        callbacks.onDone?.(parsed);
      }
    } catch {
      // Ignore malformed SSE payload lines
    }
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");

    let splitIdx = buffer.indexOf("\n\n");
    while (splitIdx !== -1) {
      const block = buffer.slice(0, splitIdx).trim();
      buffer = buffer.slice(splitIdx + 2);
      if (block) dispatchBlock(block);
      splitIdx = buffer.indexOf("\n\n");
    }
  }

  if (buffer.trim()) {
    dispatchBlock(buffer.trim());
  }
}

