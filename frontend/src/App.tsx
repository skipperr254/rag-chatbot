import { ChatWindow } from "@/components/chat/ChatWindow"
import { Header } from "@/components/layout/Header"

function App() {
  return (
    <div className="mx-auto flex h-svh max-w-3xl flex-col">
      <Header />
      <ChatWindow />
    </div>
  )
}

export default App
