def chunk_fixed(pages: list[dict], chunk_size: int = 400, overlap: int = 80) -> list[dict]:
    step = max(1, chunk_size - overlap)
    chunks: list[dict] = []
    idx = 0

    for p in pages:
        text = p["text"]
        for start in range(0, len(text), step):
            piece = text[start : start + chunk_size].strip()
            if not piece:
                continue
            idx += 1
            chunks.append(
                {
                    "chunk_id": f"fixed-{p['source']}-p{p['page']}-{idx}",
                    "strategy": "fixed",
                    "source": p["source"],
                    "page": p["page"],
                    "section": p["section"],
                    "content": piece,
                }
            )
            if start + chunk_size >= len(text):
                break

    return chunks


def chunk_by_heading(pages: list[dict]) -> list[dict]:
    chunks: list[dict] = []
    idx = 0

    for p in pages:
        current_section = p["section"]
        buffer: list[str] = []

        for line in p["text"].splitlines():
            stripped = line.strip()
            is_heading = (
                len(stripped) > 2
                and len(stripped) < 90
                and (stripped[:2] in {"1.", "2.", "3.", "4.", "5."} or stripped.startswith("#"))
            )
            if is_heading and buffer:
                idx += 1
                chunks.append(
                    {
                        "chunk_id": f"heading-{p['source']}-p{p['page']}-{idx}",
                        "strategy": "heading",
                        "source": p["source"],
                        "page": p["page"],
                        "section": current_section,
                        "content": "\n".join(buffer).strip(),
                    }
                )
                buffer = [stripped]
                current_section = stripped
            else:
                if is_heading:
                    current_section = stripped
                buffer.append(line)

        if buffer:
            content = "\n".join(buffer).strip()
            if content:
                idx += 1
                chunks.append(
                    {
                        "chunk_id": f"heading-{p['source']}-p{p['page']}-{idx}",
                        "strategy": "heading",
                        "source": p["source"],
                        "page": p["page"],
                        "section": current_section,
                        "content": content,
                    }
                )

    return chunks
