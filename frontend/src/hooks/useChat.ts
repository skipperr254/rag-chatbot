import { useCallback, useRef, useState } from "react"
import { streamChat } from "@/lib/api"
import type { ChatMessage, SourceRef } from "@/lib/types"

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [isStreaming, setIsStreaming] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const conversationIdRef = useRef<string | null>(null)

  const updateLastMessage = useCallback((patch: Partial<ChatMessage>) => {
    setMessages((prev) => {
      const next = [...prev]
      const last = next[next.length - 1]
      next[next.length - 1] = { ...last, ...patch }
      return next
    })
  }, [])

  const sendMessage = useCallback(
    async (text: string) => {
      const trimmed = text.trim()
      if (!trimmed || isStreaming) return

      setError(null)
      setMessages((prev) => [
        ...prev,
        { role: "user", content: trimmed },
        { role: "assistant", content: "", sources: [] },
      ])
      setIsStreaming(true)

      let assistantText = ""

      try {
        await streamChat(trimmed, conversationIdRef.current, (event) => {
          switch (event.type) {
            case "sources": {
              const sources: SourceRef[] = event.sources
              updateLastMessage({ sources })
              break
            }
            case "token": {
              assistantText += event.text
              updateLastMessage({ content: assistantText })
              break
            }
            case "done": {
              conversationIdRef.current = event.conversation_id
              break
            }
            case "error": {
              setError(event.message)
              break
            }
          }
        })
      } catch (err) {
        setError(err instanceof Error ? err.message : "Something went wrong")
      } finally {
        setIsStreaming(false)
      }
    },
    [isStreaming, updateLastMessage],
  )

  return { messages, isStreaming, error, sendMessage }
}
