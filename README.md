# RAG Personal Knowledge Base — 文档转换与增强管线

把 **PDF / Word / PowerPoint** 转换成干净的文本或 Markdown，并为其中的图片生成描述，作为 RAG 知识库的入库处理。

| 阶段 | 模块 | 作用 |
|---|---|---|
| 解析 / 去噪 | `denoise` | 文字版 PDF → 去噪纯文本 / 结构化 Markdown |
| 解析 | `office` | `.docx` / `.pptx` → 结构化 Markdown（含 OMML 公式线性化） |
| 内容增强 | `caption` | 为 Markdown 中的图片生成描述，填入 alt（OpenAI 视觉） |
| 内容增强 | `pdfmath` | 把 PDF 渲染出的 `![math]` 公式图转写为线性式 `$...$`（OpenAI 视觉） |
| 分块 | `chunker` | 结构感知切分 Markdown → 带层级面包屑的 chunk（JSONL） |
| 向量化 / 索引 | `indexer` | chunk JSONL → OpenAI embedding → 本地 Chroma 向量库 |
| 检索 + 生成 | `qa` | 问题 → 召回 top-k → grounding 生成答案 + 溯源（OpenAI） |

入库管线：`PDF/docx/pptx → (denoise/office) Markdown+图片 → (caption/pdfmath) 图片描述+公式填入 → (chunker) 分块 → (indexer) 向量化+入库`。
查询：`问题 → (qa) 检索 + 生成 → 答案 + 来源`。**至此端到端 RAG 打通。**（`ragbench` 提供检索评测。）

## 安装
```
python -m pip install -r requirements.txt
```
依赖：PyMuPDF、python-docx、python-pptx、openai、Pillow、pytest。

---

## PDF 去噪与导出（`denoise`）

去除文字版 PDF 的页眉 / 页脚 / 页码 / 跨页重复版权，输出干净文本；或导出结构化 Markdown（段落合并、标题推断、图片抽取、页码标记）。

**CLI:**
```
python -m denoise.cli input.pdf -o output.txt              # 纯文本
python -m denoise.cli input.pdf -o output.md --format md   # Markdown（图片落 output_assets/）
```

**作为库:**
```python
from denoise import denoise_pdf, denoise_pdf_report, denoise_pdf_to_markdown

text = denoise_pdf("input.pdf")                      # -> str
report = denoise_pdf_report("input.pdf")             # -> DenoiseResult（含空白页/行数统计）
md = denoise_pdf_to_markdown("input.pdf", asset_dir="assets")  # -> MarkdownResult
```

要点：
- 页码采用「跨页门控」，仅当页码行覆盖足够多页面时才删，避免误删正文数字。
- 单页文档跳过跨页重复检测，防止删掉靠边的正文。
- 仅支持文字版 PDF；扫描件会给出提示（OCR 暂不支持）。

---

## Office 转换（`office`）

把 `.docx` / `.pptx` 转成 Markdown：标题、段落、列表、表格、图片；PPT 额外含演讲者备注。

**CLI:**
```
python -m office.cli slides.pptx -o slides.md     # 图片落 slides_assets/
python -m office.cli report.docx -o report.md
```

**作为库:**
```python
from office import convert_to_markdown, docx_to_markdown, pptx_to_markdown

result = convert_to_markdown("deck.pptx", asset_dir="assets")  # 按扩展名分派 -> ConvertResult
```

要点：
- 图片抽取为文件 + `![]()` 引用，并按内容哈希**去重**（重复 logo 只存一份）。
- 公式（OMML）线性化为内联记法并用 `$...$` 包裹（上下标 `x^2`/`x_n`、分数 `(a)/(b)`、矩阵 `[(a,b),(c,d)]`、`sqrt`/积分/求和等）；线性化约定可用 `python -m office.cli --math-rules` 打印，写进检索用的 tool description。
- 仅支持现代格式 `.docx` / `.pptx`。

---

## 图片 Caption 增强（`caption`）

吃已产出的 Markdown + 其 `_assets/` 图片，用 OpenAI 视觉模型（`gpt-4o-mini`）为图片生成描述、填入空 alt 槽，输出 `<名>.captioned.md`，让图片内容进入纯文本检索。

**CLI:**
```
# 需先设置环境变量 OPENAI_API_KEY
python -m caption.cli doc.md -o doc.captioned.md
```

**作为库:**
```python
from caption import caption_markdown

result = caption_markdown("doc.md")   # 默认 OpenAI 客户端 -> CaptionResult
```

要点：
- 把图片所在 page/slide 区块的邻近文本一并发给模型，caption 更贴语境；`language` 可配，`auto` 随文档语言。
- 按尺寸/比例过滤装饰小图；同一图片去重，只调一次 API。
- 单图失败隔离（缺图 / API 异常 → 计入 `failed`、保留空 alt，不中断整轮）。
- 只处理空 alt `![]()`，重跑幂等。

---

## PDF 公式识别（`pdfmath`）

PDF 里的数学是二维散落字形，直接抽取会碎裂（`y²`→`y2`、`dy/dt` 拆行）。两段式处理：

1. **denoise 端**（开 `math_mode=True`）：用几何信号（上标 flag / 小字号 / 数学符号 / 分数线）在块级检测数学，把数学块**渲染成图**，在 markdown 原位输出 `![math](...)`，跳过乱码文本。
2. **pdfmath 端**：把这些 `![math]` 图用视觉模型按 office 的 `MATH_NOTATION_RULES` 约定转写为 `$线性式$`。

```python
from denoise import denoise_pdf_to_markdown
denoise_pdf_to_markdown("book.pdf", asset_dir="assets", math_mode=True)  # 产出含 ![math]
```
```
# 需先设置环境变量 OPENAI_API_KEY
python -m pdfmath.cli book.md -o book.math.md
```

要点：
- `math_mode` 默认关闭，开启才渲染数学块（向后兼容、零额外开销）。
- 块级检测是启发式：误判只多一次视觉调用，漏判则该公式仍保留为原文本。
- 标记隔离：`pdfmath` 只认 `![math]`，`caption` 只填空 alt `![]()`，互不干扰、可任意顺序跑。

---

## 结构感知分块（`chunker`）

把 Markdown 按结构切成 chunk（供后续 embedding / 向量库入库），每个 chunk 自带层级面包屑 + 上下文头。

```
python -m chunker.cli doc.md -o doc.chunks.jsonl
```
```python
from chunker import chunk_markdown, write_jsonl
chunks = chunk_markdown("doc.md", target_tokens=800, overlap_ratio=0.15)  # -> list[Chunk]
```

要点：
- 结构感知：在标题、`<!-- page N -->` 边界与目标大小处切，不跨章节；大章节按 `target_tokens` 切 + `overlap_ratio` 重叠。
- **上下文头**拼进 chunk 文本并一起被 embedding：`[文档: stem › 章节 › 子标题 · 第N页]`，让片段自带来源与层级。
- 元数据：`heading_path`（层级面包屑）、`page`、`parent_id`（同章节链，隐式 graph）、`order`。
- 输出 JSONL（每行一个 chunk），是向量库入库的通用格式。

---

## 向量化 + 向量库（`indexer`）

把 chunk JSONL 向量化并存入本地 Chroma 向量库，供检索。

```
# 需先设置环境变量 OPENAI_API_KEY
python -m indexer.cli doc.chunks.jsonl --db ./vecdb --collection knowledge
```
```python
from indexer import index_jsonl, ChromaStore
index_jsonl("doc.chunks.jsonl", db_path="./vecdb")     # -> 入库条数
store = ChromaStore("./vecdb", "knowledge")
hits = store.query(query_embedding, k=5)               # [{id, document, metadata, distance}]
```

要点：
- embedding 模型 **OpenAI `text-embedding-3-small`**（多语言，中英混检）；可注入客户端，测试离线不花钱。
- **embed 用 chunk 的 `text`（含上下文头）、存 `body`（干净正文）** —— 上下文增强向量、返回干净内容 + 元数据（供溯源/生成）。
- 向量库 **Chroma**（嵌入式持久化、cosine、元数据过滤）；向量由我方提供，不触发模型下载。

---

## 问答（`qa`）— 检索 + 生成

端到端问答：问题 → 向量库召回 top-k → grounding 生成答案 + 溯源。

```
# 需 OPENAI_API_KEY；索引已由 indexer 建好
python -m qa.cli "这个 ODE 的阶数是多少？" --db ./vecdb
```
```python
from qa import ask
res = ask("What is the order of the ODE?", db_path="./vecdb")   # -> RagAnswer(answer, sources)
```

要点：
- **grounding**：系统提示强制"只依据召回的上下文作答，无据就说未找到、不编"；空召回**短路不调 LLM**。
- **溯源**：`sources` 含 doc / 章节 / 页码 / chunk id；CLI 在答案后附来源列表。
- 生成 prompt 带 `MATH_NOTATION_RULES`，让 LLM 正确解读检索文本里的 `y^2`、`(dy)/(dt)`、矩阵 `[(..),(..)]`。
- 生成用 `gpt-4o-mini`；可注入 chat/embedder，测试离线。

---

## 检索评测（`ragbench`）

评测**检索**质量（生成评测待第 7–8 步）。从 chunk JSONL 合成中英双语标注集，对 Chroma 索引跑 Recall@k + MRR，**中英分开报告**以量化跨语言检索损失。用于回归/消融：改 chunk 大小、embedding、`k` 后重跑看指标涨跌。

```
# 需 OPENAI_API_KEY
python -m ragbench.cli gen doc.chunks.jsonl -o golden.jsonl --n 50   # 合成标注集（LLM 出题）
python -m ragbench.cli run golden.jsonl --db ./vecdb                 # 跑指标，中英分开打印
```

要点：
- 标注集合成：过滤低质 chunk → 随机抽样 → LLM 为每 chunk 生成英/中各一问（gold=该 chunk）；落成可编辑 JSONL、`seed` 可复现。
- 指标 `Recall@k`（k=1/3/5/10）+ `MRR`，按语言分组 → 直接看出"中文查英文"的跨语言间隙。

---

## 测试
```
python -m pytest
```
（`caption` / `pdfmath` / `indexer` / `ragbench` / `qa` 的测试默认全程 mock，不联网、不产生 API 费用。）

## 路线图（已规划，未实现）
- 生成侧评测（faithfulness / 答案正确性，LLM-as-judge）
