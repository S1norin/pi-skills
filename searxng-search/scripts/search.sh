#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# SearXNG search script for pi agent skills

set -euo pipefail

SEARXNG_URL="${SEARXNG_URL:-http://localhost:8888}"
CATEGORY="general"
LIMIT=5
VERBOSE=0

usage() {
    echo "Usage: $0 \"query\" [--category CAT] [--limit N] [--verbose]"
    echo ""
    echo "Options:"
    echo "  --category CAT   Search category (general, images, news, videos, it, science, files)"
    echo "  --limit N        Max results (default: 5)"
    echo "  --verbose        Show full snippets and metadata"
    echo ""
    echo "Environment:"
    echo "  SEARXNG_URL      SearXNG instance URL (default: http://localhost:8888)"
    exit 1
}

# Parse arguments
if [ $# -eq 0 ]; then
    usage
fi

QUERY=""
while [ $# -gt 0 ]; do
    case "$1" in
        --category)
            CATEGORY="$2"
            shift 2
            ;;
        --limit)
            LIMIT="$2"
            shift 2
            ;;
        --verbose)
            VERBOSE=1
            shift
            ;;
        --help|-h)
            usage
            ;;
        -*)
            echo "Unknown option: $1" >&2
            usage
            ;;
        *)
            QUERY="$1"
            shift
            ;;
    esac
done

if [ -z "$QUERY" ]; then
    echo "Error: Search query is required" >&2
    usage
fi

# Perform search
RESPONSE=$(curl -s --max-time 15 -X POST "$SEARXNG_URL/search" \
    -d "q=$(python3 -c "import urllib.parse,sys; print(urllib.parse.quote(sys.argv[1]))" "$QUERY")" \
    -d "categories=$CATEGORY" \
    -d "language=all" \
    -d "format=json" \
    -H "Content-Type: application/x-www-form-urlencoded" 2>/dev/null) || {
    echo "Error: Failed to connect to SearXNG at $SEARXNG_URL" >&2
    echo "Is the SearXNG instance running?" >&2
    exit 1
}

# Parse and display results
echo "$RESPONSE" | python3 -c "
import sys, json

try:
    data = json.loads(sys.stdin.read())
except json.JSONDecodeError:
    print('Error: Invalid JSON response from SearXNG', file=sys.stderr)
    sys.exit(1)

results = data.get('results', [])
answers = data.get('answers', [])
suggestions = data.get('suggestions', [])
limit = int('${LIMIT}')
verbose = int('${VERBOSE}')

# Show direct answers first
for ans in answers:
    if isinstance(ans, dict) and 'answer' in ans:
        print(f'Answer: {ans[\"answer\"]}')
        print('---')

# Show results
count = 0
for r in results[:limit]:
    title = r.get('title', 'No title')
    url = r.get('url', '')
    content = r.get('content', '')
    engine = r.get('engine', '')
    published_date = r.get('publishedDate', '')
    
    print(f'Title: {title}')
    print(f'URL: {url}')
    
    if verbose:
        if content:
            # Clean HTML tags from content
            import re
            content = re.sub(r'<[^>]+>', '', content)
            print(f'Snippet: {content[:500]}')
        if engine:
            print(f'Source: {engine}')
        if published_date:
            print(f'Date: {published_date}')
    elif content:
        import re
        content = re.sub(r'<[^>]+>', '', content)
        print(f'Snippet: {content[:200]}')
    
    print('---')
    count += 1

if count == 0:
    print('No results found.')

# Show suggestions
if suggestions and verbose:
    print(f'Suggested searches: {', '.join(suggestions[:5])}')

# Show total count
total = data.get('number_of_results', 0)
if total:
    print(f'(Total: {total} results, showing {count})')
"
