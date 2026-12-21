#!/usr/bin/env python3
"""Scan a small QA documentation portfolio and report hygiene signals."""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from difflib import SequenceMatcher
from pathlib import Path

SIGNAL_ORDER = [
    "missing_owner",
    "missing_reader",
    "missing_decision",
    "missing_trigger",
    "missing_review_date",
    "stale_review",
    "orphan_document",
    "duplicate_exact",
    "duplicate_near",
]

EMPTY_VALUES = {"", "none", "n/a", "na", "-", "null"}
ONE_OFF_VALUES = {"one-off", "one_off", "oneoff", "record", "immutable"}


@dataclass
class Document:
    path: Path
    metadata: dict[str, str]
    body: str
    normalized: str
    exact_hash: str
    incoming_links: int = 0
    duplicate_of: str = ""
    duplicate_similarity: float = 0.0
    duplicate_exact: bool = False


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse the simple key/value frontmatter used by the fixture."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    metadata: dict[str, str] = {}
    end_index = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end_index = index
            break
        line = lines[index]
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip()

    if end_index is None:
        return {}, text
    return metadata, "\n".join(lines[end_index + 1 :])


def normalize_body(body: str) -> str:
    text = re.sub(r"```.*?```", " ", body, flags=re.DOTALL)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[#>*_`|-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def parse_date(value: str) -> date | None:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def is_empty(value: str | None) -> bool:
    return (value or "").strip().lower() in EMPTY_VALUES


def is_one_off(metadata: dict[str, str]) -> bool:
    return metadata.get("lifetime", "").strip().lower() in ONE_OFF_VALUES


def load_documents(folder: Path) -> list[Document]:
    documents: list[Document] = []
    for path in sorted(folder.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        metadata, body = split_frontmatter(raw)
        normalized = normalize_body(body)
        documents.append(
            Document(
                path=path,
                metadata=metadata,
                body=body,
                normalized=normalized,
                exact_hash=hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
            )
        )
    return documents


def count_incoming_links(documents: list[Document]) -> None:
    for target in documents:
        count = 0
        for source in documents:
            if source.path == target.path:
                continue
            source_text = source.body + "\n" + "\n".join(source.metadata.values())
            if target.path.name in source_text:
                count += 1
        target.incoming_links = count


def mark_duplicates(documents: list[Document], threshold: float) -> None:
    pairs: list[tuple[Document, Document, float, bool]] = []
    by_name = {document.path.name: document for document in documents}
    for left_index, left in enumerate(documents):
        for right in documents[left_index + 1 :]:
            exact = left.exact_hash == right.exact_hash
            similarity = 1.0 if exact else SequenceMatcher(None, left.normalized, right.normalized).ratio()
            if exact or similarity >= threshold:
                pairs.append((left, right, similarity, exact))

    parent = {name: name for name in by_name}

    def find(name: str) -> str:
        while parent[name] != name:
            parent[name] = parent[parent[name]]
            name = parent[name]
        return name

    def union(left_name: str, right_name: str) -> None:
        left_root = find(left_name)
        right_root = find(right_name)
        if left_root != right_root:
            parent[right_root] = left_root

    for left, right, _, _ in pairs:
        union(left.path.name, right.path.name)

    groups: dict[str, list[Document]] = {}
    for name, document in by_name.items():
        groups.setdefault(find(name), []).append(document)

    for group in groups.values():
        if len(group) < 2:
            continue
        canonical = sorted(group, key=lambda doc: (-doc.incoming_links, doc.path.name))[0]
        for document in sorted(group, key=lambda doc: doc.path.name):
            if document is canonical:
                continue
            best_similarity = 0.0
            exact = False
            for left, right, similarity, pair_exact in pairs:
                pair_names = {left.path.name, right.path.name}
                if pair_names == {document.path.name, canonical.path.name}:
                    best_similarity = similarity
                    exact = pair_exact
                    break
            document.duplicate_of = canonical.path.name
            document.duplicate_similarity = best_similarity
            document.duplicate_exact = exact


def document_signals(document: Document, as_of: date, stale_days: int) -> tuple[list[str], int | None]:
    metadata = document.metadata
    signals: set[str] = set()
    reviewed = parse_date(metadata.get("lastReviewed", ""))
    age_days: int | None = None

    if is_empty(metadata.get("owner")):
        signals.add("missing_owner")
    if is_empty(metadata.get("reader")):
        signals.add("missing_reader")
    if is_empty(metadata.get("decision")):
        signals.add("missing_decision")
    if reviewed is None:
        signals.add("missing_review_date")
    else:
        age_days = (as_of - reviewed).days

    one_off = is_one_off(metadata)
    if not one_off and is_empty(metadata.get("updateTrigger")):
        signals.add("missing_trigger")
    if not one_off and age_days is not None and age_days > stale_days:
        signals.add("stale_review")

    entrypoint = metadata.get("documentType", "").strip().lower() == "index" or metadata.get("entryPoint", "").lower() == "true"
    if document.incoming_links == 0 and not entrypoint:
        signals.add("orphan_document")
    if document.duplicate_of:
        signals.add("duplicate_exact" if document.duplicate_exact else "duplicate_near")

    return [signal for signal in SIGNAL_ORDER if signal in signals], age_days


def audit(folder: Path, as_of: date, stale_days: int = 90, similarity_threshold: float = 0.85) -> list[dict[str, object]]:
    documents = load_documents(folder)
    count_incoming_links(documents)
    mark_duplicates(documents, similarity_threshold)

    rows: list[dict[str, object]] = []
    for document in documents:
        metadata = document.metadata
        signals, age_days = document_signals(document, as_of, stale_days)
        rows.append(
            {
                "document": document.path.name,
                "owner": metadata.get("owner", ""),
                "reader": metadata.get("reader", ""),
                "decision": metadata.get("decision", ""),
                "lifetime": metadata.get("lifetime", ""),
                "update_trigger": metadata.get("updateTrigger", ""),
                "last_reviewed": metadata.get("lastReviewed", ""),
                "age_days": "" if age_days is None else age_days,
                "canonical_location": metadata.get("canonicalLocation", ""),
                "required_by_compliance": metadata.get("requiredByCompliance", ""),
                "incoming_links": document.incoming_links,
                "duplicate_of": document.duplicate_of,
                "duplicate_similarity": f"{document.duplicate_similarity:.2f}" if document.duplicate_of else "",
                "signals": ";".join(signals),
            }
        )
    return rows


def write_csv(rows: list[dict[str, object]], output) -> None:
    fieldnames = [
        "document",
        "owner",
        "reader",
        "decision",
        "lifetime",
        "update_trigger",
        "last_reviewed",
        "age_days",
        "canonical_location",
        "required_by_compliance",
        "incoming_links",
        "duplicate_of",
        "duplicate_similarity",
        "signals",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Folder containing Markdown documents")
    parser.add_argument("--out", type=Path, help="Write CSV to this file instead of stdout")
    parser.add_argument("--as-of", type=parse_date, default=date.today(), help="Reference date, YYYY-MM-DD")
    parser.add_argument("--stale-days", type=int, default=90, help="Living documents older than this are stale")
    parser.add_argument("--similarity", type=float, default=0.85, help="Near-duplicate threshold from 0 to 1")
    args = parser.parse_args()

    if args.as_of is None:
        parser.error("--as-of must use YYYY-MM-DD")
    if not args.folder.is_dir():
        parser.error(f"not a directory: {args.folder}")

    rows = audit(args.folder, args.as_of, args.stale_days, args.similarity)
    if args.out:
        with args.out.open("w", encoding="utf-8", newline="") as output_file:
            write_csv(rows, output_file)
    else:
        write_csv(rows, sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
