import { MarkdownAnswer } from "@/components/chat/MarkdownAnswer"
import { SourceCitations } from "@/components/chat/SourceCitations"
import type { ChatMessage } from "@/lib/types"
import { cn } from "@/lib/utils"

export function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user"

  return (
    <div className={cn("flex", isUser ? "justify-end" : "justify-start")}>
      <div
        className={cn(
          "max-w-[85%] rounded-lg px-3 py-2 text-sm",
          isUser ? "bg-primary text-primary-foreground" : "bg-muted text-foreground",
        )}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">{message.content}</p>
        ) : (
          <MarkdownAnswer content={message.content || " "} />
        )}
        {!isUser && message.sources && <SourceCitations sources={message.sources} />}
      </div>
    </div>
  )
}
