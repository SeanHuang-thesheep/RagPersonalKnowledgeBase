import json
import os
import re
from dataclasses import asdict

from .model import Chunk

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_PAGE = re.compile(r"^<!--\s*(?:page|slide)\s+(\d+)\s*-->\s*$")


def _estimate_tokens(text: str) -> int:
    # 近似占位：字符数/4。B 阶段选定 embedding 后可换成真 tokenizer。
    return max(1, len(text) // 4)


def _context_header(doc_title, heading_path, page) -> str:
    s = f"[文档: {doc_title}"
    if heading_path:
        s += " › " + " › ".join(heading_path)
    if page is not None:
        s += f" · 第{page}页"
    return s + "]"


def chunk_markdown(md_path, *, target_tokens=800, overlap_ratio=0.15, add_context_header=True):
    if not os.path.isfile(md_path):
        raise FileNotFoundError(f"Markdown not found: {md_path}")
    source = os.path.basename(md_path)
    stem = os.path.splitext(source)[0]
    with open(md_path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    chunks = []
    heading_stack = []      # list[(level, title)]
    current_page = None
    chunk_start_page = None
    buffer_blocks = []      # list[str]
    cur_block = []          # list[str]
    order = 0
    prev = None             # last emitted Chunk
    new_content = False

    def heading_path():
        return [t for (_lv, t) in heading_stack]

    def flush_block():
        nonlocal cur_block, new_content
        if cur_block:
            b = "\n".join(cur_block).strip()
            if b:
                buffer_blocks.append(b)
                new_content = True
            cur_block = []

    def buffer_text():
        return "\n\n".join(buffer_blocks).strip()

    def emit(overlap_seed=None):
        nonlocal order, prev, buffer_blocks, chunk_start_page, new_content
        body = buffer_text()
        if not body or not new_content:
            # 无正文，或缓冲里只剩上一块的重叠种子（无新内容）→ 不产出孤儿 chunk
            buffer_blocks = [overlap_seed] if overlap_seed else []
            new_content = False
            chunk_start_page = current_page
            return
        hp = heading_path()
        page = chunk_start_page
        header = _context_header(stem, hp, page) if add_context_header else None
        text = (header + "\n\n" + body) if header else body
        cid = f"{stem}-{order}"
        parent = prev.id if (prev is not None and prev.heading_path == hp) else None
        ch = Chunk(id=cid, text=text, body=body, doc_title=stem, source=source,
                   heading_path=hp, page=page, parent_id=parent, order=order)
        chunks.append(ch)
        prev = ch
        order += 1
        buffer_blocks = [overlap_seed] if overlap_seed else []
        new_content = False
        chunk_start_page = current_page

    for line in lines:
        hm = _HEADING.match(line)
        pm = _PAGE.match(line)
        if hm:
            flush_block()
            emit()
            level = len(hm.group(1))
            title = hm.group(2).strip()
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()
            heading_stack.append((level, title))
            chunk_start_page = current_page
            continue
        if pm:
            current_page = int(pm.group(1))
            if not buffer_blocks and not cur_block:
                chunk_start_page = current_page
            continue
        if line.strip() == "":
            flush_block()
            bt = buffer_text()
            # 已知局限：单个超过 target 的块（无空行的长段落）不硬切，整块成一个 chunk。
            if bt and _estimate_tokens(bt) > target_tokens:
                seed = bt[-int(len(bt) * overlap_ratio):] if overlap_ratio > 0 else None
                emit(overlap_seed=seed)
            continue
        cur_block.append(line)

    flush_block()
    emit()
    return chunks


def write_jsonl(chunks, out_path):
    with open(out_path, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(asdict(c), ensure_ascii=False) + "\n")
