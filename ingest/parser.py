from pathlib import Path
import fitz


def parse_pdf(pdf_path: Path) -> list[dict]:
    doc = fitz.open(pdf_path)
    pages: list[dict] = []

    for page_idx, page in enumerate(doc, start=1):
        raw_text = page.get_text("text").strip()
        lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]

        section = "General"
        for ln in lines:
            if ln[:2] in {"1.", "2.", "3.", "4.", "5."} or ln.startswith("#"):
                section = ln
                break

        tables_md: list[str] = []
        tab_finder = page.find_tables()
        for tab in tab_finder.tables:
            extracted = tab.extract()
            if extracted:
                header = [str(c or "").strip() for c in extracted[0]]
                sep = ["---"] * len(header)
                md_lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(sep) + " |"]
                for row in extracted[1:]:
                    cells = [str(c or "").strip().replace("\n", " ") for c in row]
                    md_lines.append("| " + " | ".join(cells) + " |")
                tables_md.append("\n".join(md_lines))

        combined_text = raw_text
        if tables_md:
            combined_text = f"{combined_text}\n\n[Tables]\n" + "\n\n".join(tables_md)

        pages.append(
            {
                "source": pdf_path.name,
                "page": page_idx,
                "section": section,
                "text": combined_text,
            }
        )

    doc.close()
    return pages
