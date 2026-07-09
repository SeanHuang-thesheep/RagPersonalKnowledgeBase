from dataclasses import dataclass


@dataclass
class RagAnswer:
    answer: str
    sources: list   # [{id, doc_title, heading_path, page, distance, document}]
