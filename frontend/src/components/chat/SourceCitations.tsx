import { Badge } from "@/components/ui/badge"
import type { SourceRef } from "@/lib/types"

export function SourceCitations({ sources }: { sources: SourceRef[] }) {
  if (sources.length === 0) return null

  return (
    <div className="mt-2 flex flex-col gap-1.5">
      <p className="text-xs font-medium text-muted-foreground">Sources</p>
      <div className="flex flex-col gap-1.5">
        {sources.map((source) => (
          <a
            key={source.id}
            href={source.url ?? undefined}
            target="_blank"
            rel="noreferrer"
            className="flex items-start gap-2 rounded-md border border-border bg-card p-2 text-xs transition-colors hover:bg-muted"
          >
            <Badge variant="secondary" className="mt-0.5 shrink-0">
              {source.id}
            </Badge>
            <span className="min-w-0">
              <span className="block truncate font-medium">{source.section || source.title}</span>
              <span className="block truncate text-muted-foreground">{source.snippet}</span>
            </span>
          </a>
        ))}
      </div>
    </div>
  )
}
