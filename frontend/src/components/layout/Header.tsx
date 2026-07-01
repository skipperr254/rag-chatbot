export function Header() {
  return (
    <header className="border-b border-border px-6 py-4">
      <h1 className="text-lg font-semibold">FastAPI Docs Assistant</h1>
      <p className="text-sm text-muted-foreground">
        Ask a question about FastAPI — answers are grounded in the official docs, with citations.
      </p>
    </header>
  )
}
