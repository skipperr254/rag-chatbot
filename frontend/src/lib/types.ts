export interface SourceRef {
  id: number
  title: string
  section: string
  url: string | null
  snippet: string
}

export interface ChatMessage {
  role: "user" | "assistant"
  content: string
  sources?: SourceRef[]
}

export type StreamEvent =
  | { type: "sources"; sources: SourceRef[] }
  | { type: "token"; text: string }
  | {
      type: "done"
      conversation_id: string
      usage: { input_tokens: number; output_tokens: number }
    }
  | { type: "error"; message: string }
