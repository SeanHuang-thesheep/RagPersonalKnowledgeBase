from dataclasses import dataclass


@dataclass
class Chunk:
    id: str
    text: str               # 上下文头 + body
    body: str               # 仅正文
    doc_title: str          # 文件名 stem
    source: str             # 源文件名 basename
    heading_path: list      # list[str] 完整标题栈
    page: int | None        # chunk 起始处页码
    parent_id: str | None   # 同章节内上一个 chunk id
    order: int              # 全文序号
