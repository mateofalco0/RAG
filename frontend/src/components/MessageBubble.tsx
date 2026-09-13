import type { Source } from "../api";

export interface Message {
  role: "user" | "assistant";
  text: string;
  sources?: Source[];
}

export function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === "user";

  return (
    <div className={`message ${isUser ? "message-user" : "message-assistant"}`}>
      <p className="message-text">{message.text}</p>

      {message.sources && message.sources.length > 0 && (
        <div className="message-sources">
          <span className="message-sources-label">Sources:</span>
          <ul>
            {message.sources.map((source, index) => (
              <li key={index}>
                {source.source} — chunk {source.chunk_index}
                {source.page != null ? `, page ${source.page}` : ""}
                {" "}
                <span className="similarity">({(source.similarity * 100).toFixed(0)}% match)</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
