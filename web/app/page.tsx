"use client";

import { FormEvent, useState } from "react";

type Citation = { id: string; title: string; page: number; url: string };
type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
  question?: string;
  citations?: Citation[];
  feedback?: "up" | "down";
};

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8001";

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const question = input.trim();
    if (!question || loading) return;

    setError(null);
    setInput("");
    setLoading(true);

    const botId = `a-${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      { id: `u-${Date.now()}`, role: "user", content: question },
      { id: botId, role: "assistant", content: "", question, citations: [] },
    ]);

    try {
      const res = await fetch(`${API_BASE}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      if (!res.ok || !res.body) throw new Error(`API returned ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";

        for (const chunk of parts) {
          if (!chunk.startsWith("data: ")) continue;
          const data = JSON.parse(chunk.slice(6));
          if (data.type === "token") {
            setMessages((prev) =>
              prev.map((m) => (m.id === botId ? { ...m, content: m.content + data.text } : m))
            );
          } else if (data.type === "citations") {
            setMessages((prev) =>
              prev.map((m) => (m.id === botId ? { ...m, citations: data.items } : m))
            );
          }
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reach /ask");
      setMessages((prev) => prev.filter((m) => m.id !== botId));
    } finally {
      setLoading(false);
    }
  }

  async function sendFeedback(msg: Message, rating: "up" | "down") {
    try {
      const res = await fetch(`${API_BASE}/feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message_id: msg.id,
          question: msg.question || "",
          answer: msg.content,
          rating,
        }),
      });
      if (!res.ok) throw new Error("Feedback failed");
      setMessages((prev) => prev.map((m) => (m.id === msg.id ? { ...m, feedback: rating } : m)));
    } catch {
      setError("Could not save feedback. Check if the backend is running.");
    }
  }

  return (
    <main className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col items-center p-6">
      <div className="w-full max-w-2xl flex flex-col flex-1 gap-4">
        <header className="border-b border-zinc-800 pb-3">
          <h1 className="text-xl font-semibold">AI Studio Chat (Day 20)</h1>
          <p className="text-sm text-zinc-400">Streaming from <code>/ask</code> with citations &amp; feedback</p>
        </header>

        <section className="flex-1 space-y-4 overflow-y-auto py-2">
          {messages.map((m) => (
            <div
              key={m.id}
              className={`rounded-lg p-3 text-sm ${
                m.role === "user"
                  ? "bg-blue-600/20 border border-blue-500/30 ml-12"
                  : "bg-zinc-900 border border-zinc-800 mr-8"
              }`}
            >
              <p className="whitespace-pre-wrap leading-relaxed">
                {m.content || (loading && m.role === "assistant" ? "Thinking..." : "")}
              </p>

              {m.citations && m.citations.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {m.citations.map((c) => (
                    <a
                      key={`${m.id}-${c.id}`}
                      href={c.url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-xs px-2 py-1 rounded-full bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-blue-300"
                    >
                      [{c.id}] {c.title} (p.{c.page})
                    </a>
                  ))}
                </div>
              )}

              {m.role === "assistant" && m.content && !loading && (
                <div className="mt-3 flex items-center gap-2 text-xs text-zinc-400">
                  <span>Helpful?</span>
                  <button
                    onClick={() => sendFeedback(m, "up")}
                    className={`px-2 py-1 rounded border ${
                      m.feedback === "up"
                        ? "bg-emerald-600/30 border-emerald-500 text-emerald-200"
                        : "border-zinc-700 hover:bg-zinc-800"
                    }`}
                  >
                    👍
                  </button>
                  <button
                    onClick={() => sendFeedback(m, "down")}
                    className={`px-2 py-1 rounded border ${
                      m.feedback === "down"
                        ? "bg-red-600/30 border-red-500 text-red-200"
                        : "border-zinc-700 hover:bg-zinc-800"
                    }`}
                  >
                    👎
                  </button>
                  {m.feedback && <span className="text-zinc-500">Saved!</span>}
                </div>
              )}
            </div>
          ))}
        </section>

        {error && (
          <div className="rounded-md bg-red-950/60 border border-red-700/60 px-3 py-2 text-xs text-red-200">
            Error: {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="flex gap-2 pt-2 border-t border-zinc-800">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question..."
            className="flex-1 rounded-md bg-zinc-900 border border-zinc-700 px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
          />
          <button
            type="submit"
            disabled={loading}
            className="rounded-md bg-blue-600 hover:bg-blue-500 disabled:opacity-50 px-4 py-2 text-sm font-medium"
          >
            {loading ? "..." : "Send"}
          </button>
        </form>
      </div>
    </main>
  );
}
