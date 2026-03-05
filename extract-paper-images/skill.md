---
name: extract-paper-images
description: Extract figure images from arXiv papers via ar5iv HTML renders
---

# Paper Image Extractor

## Goal
Extract figure images from an arXiv paper using ar5iv HTML renders.

## Input
Accept: arXiv ID (e.g., "2403.12345")

## Workflow

### Step 1: Fetch images

```bash
cd "$SKILL_DIR"
uv run python -c "
from scripts.fetch_paper_images import fetch_paper_images
import json
urls = fetch_paper_images('{ARXIV_ID}', max_images=5)
print(json.dumps(urls, indent=2))
"
```

### Step 2: Report results

Show the list of image URLs found. If ar5iv is unavailable, report that and link to the PDF instead.

## Notes

- Images come from ar5iv.labs.arxiv.org HTML renders
- Very recent papers may not have ar5iv versions yet
- Returns up to `max_images` figure URLs
