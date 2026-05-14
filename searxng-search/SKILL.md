---
name: searxng-search
description: Web search via a local SearXNG instance. Use for searching the web, finding documentation, facts, code examples, or any information not available locally. Supports general, images, news, videos, and IT categories.
---

# SearXNG Web Search

Search the web through a local SearXNG metasearch instance.

## Prerequisites

A running SearXNG instance. Default URL is `http://localhost:8888`. Override with `SEARXNG_URL` env var.

**Important:** JSON format must be enabled in `settings.yml`:
```yaml
ui:
  formats:
    - html
    - json   # <-- required for API access
```

## Quick Search

```bash
bash ~/.pi/agent/skills/searxng-search/scripts/search.sh "your search query"
```

## Options

```bash
# Basic search (general category)
bash ~/.pi/agent/skills/searxng-search/scripts/search.sh "query"

# Specific category: general, images, news, videos, it, science, files
bash ~/.pi/agent/skills/searxng-search/scripts/search.sh "query" --category news

# Limit results (default: 5)
bash ~/.pi/agent/skills/searxng-search/scripts/search.sh "query" --limit 10

# Custom SearXNG URL
SEARXNG_URL=http://localhost:8080 bash ~/.pi/agent/skills/searxng-search/scripts/search.sh "query"

# Verbose output (includes snippets)
bash ~/.pi/agent/skills/searxng-search/scripts/search.sh "query" --verbose
```

## Output Format

Each result outputs:
```
Title: <title>
URL: <url>
Snippet: <content preview>
---
```

## Categories

| Category | Description |
|---|---|
| `general` | General web search (default) |
| `images` | Image search |
| `news` | News articles |
| `videos` | Video results |
| `it` | Technology/IT |
| `science` | Scientific papers |
| `files` | File downloads |

## Direct API Usage

The search script POSTs to `/search` with `format=json`:

```bash
curl -s -X POST "$SEARXNG_URL/search" \
  -d "q=QUERY" \
  -d "categories=general" \
  -d "language=all" \
  -d "format=json" \
  -H "Content-Type: application/x-www-form-urlencoded"
```

Response JSON structure:
```json
{
  "results": [
    {
      "title": "Result Title",
      "url": "https://example.com",
      "content": "Snippet text...",
      "engine": "google"
    }
  ],
  "suggestions": ["related query 1", "related query 2"],
  "answers": [{"answer": "direct answer"}]
}
```

## Troubleshooting

- **Connection refused**: Ensure SearXNG is running (`curl http://localhost:8888/`)
- **Empty results**: Check the instance has engines enabled in `settings.yml`
- **Timeout**: Increase curl timeout or check network connectivity
