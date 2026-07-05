import argparse
import os
import sys

from .chunk import chunk_markdown, write_jsonl


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把 Markdown 结构感知分块为 JSONL。")
    parser.add_argument("input", help="输入 .md 路径")
    parser.add_argument("-o", "--output", help="输出 .jsonl（默认 <名>.chunks.jsonl）")
    parser.add_argument("--target-tokens", type=int, default=800)
    parser.add_argument("--overlap", type=float, default=0.15)
    parser.add_argument("--no-context-header", action="store_true")
    args = parser.parse_args(argv)

    out = args.output or (os.path.splitext(args.input)[0] + ".chunks.jsonl")
    try:
        chunks = chunk_markdown(
            args.input,
            target_tokens=args.target_tokens,
            overlap_ratio=args.overlap,
            add_context_header=not args.no_context_header,
        )
        write_jsonl(chunks, out)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(f"chunks: {len(chunks)} -> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
