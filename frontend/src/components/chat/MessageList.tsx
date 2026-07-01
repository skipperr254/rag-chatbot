import { useEffect, useRef } from "react"
import { MessageBubble } from "@/components/chat/MessageBubble"
import { StreamingIndicator } from "@/components/chat/StreamingIndicator"
import { ScrollArea } from "@/components/ui/scroll-area"
import type { ChatMessage } from "@/lib/types"

export function MessageList({
  messages,
  isStreaming,
}: {
  messages: ChatMessage[]
  isStreaming: boolean
}) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  const lastMessage = messages[messages.length - 1]
  const waitingForFirstToken =
    isStreaming && lastMessage?.role === "assistant" && lastMessage.content === ""

  if (messages.length === 0) {
    return (
      <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground">
        Ask a question to get started, e.g. "How do I add a request body to a path operation?"
      </div>
    )
  }

  return (
    <ScrollArea className="flex-1">
      <div className="flex flex-col gap-3 p-4">
        {messages.map((message, i) => (
          <MessageBubble key={i} message={message} />
        ))}
        {waitingForFirstToken && <StreamingIndicator />}
        <div ref={bottomRef} />
      </div>
    </ScrollArea>
  )
}
