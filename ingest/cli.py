import argparse
from pathlib import Path
from sentence_transformers import SentenceTransformer
from ingest.chunker import chunk_by_heading, chunk_fixed
from ingest.parser import parse_pdf
from ingest.store import MODEL_NAME, store_chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest PDFs into pgvector with selectable chunking")
    parser.add_argument("--strategy", choices=["fixed", "heading"], required=True)
    parser.add_argument("--chunk-size", type=int, default=400)
    parser.add_argument("--overlap", type=int, default=80)
    parser.add_argument("--docs-dir", type=str, default="docs")
    args = parser.parse_args()

    pdf_files = sorted(Path(args.docs_dir).glob("*.pdf"))
    if not pdf_files:
        raise SystemExit(f"No PDFs found in {args.docs_dir}")

    all_pages = []
    for pdf in pdf_files:
        all_pages.extend(parse_pdf(pdf))

    if args.strategy == "fixed":
        chunks = chunk_fixed(all_pages, chunk_size=args.chunk_size, overlap=args.overlap)
    else:
        chunks = chunk_by_heading(all_pages)

    model = SentenceTransformer(MODEL_NAME)
    count = store_chunks(args.strategy, chunks, model)
    print(f"Ingested {count} chunks using strategy='{args.strategy}' from {len(pdf_files)} PDFs.")


if __name__ == "__main__":
    main()
