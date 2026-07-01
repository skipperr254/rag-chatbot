import { ChatInput } from "@/components/chat/ChatInput"
import { MessageList } from "@/components/chat/MessageList"
import { useChat } from "@/hooks/useChat"

export function ChatWindow() {
  const { messages, isStreaming, error, sendMessage } = useChat()

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <MessageList messages={messages} isStreaming={isStreaming} />
      {error && (
        <p className="border-t border-border bg-destructive/10 px-4 py-2 text-sm text-destructive">
          {error}
        </p>
      )}
      <ChatInput onSend={sendMessage} disabled={isStreaming} />
    </div>
  )
}
