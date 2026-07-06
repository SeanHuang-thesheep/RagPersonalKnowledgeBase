import argparse
import sys

from .pipeline import index_jsonl


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把 chunk JSONL 向量化并存入 Chroma。")
    parser.add_argument("input", help="输入 .chunks.jsonl 路径")
    parser.add_argument("--db", default="./vecdb", help="Chroma 持久化目录")
    parser.add_argument("--collection", default="knowledge")
    parser.add_argument("--batch-size", type=int, default=64)
    args = parser.parse_args(argv)

    try:
        n = index_jsonl(
            args.input,
            db_path=args.db,
            collection=args.collection,
            batch_size=args.batch_size,
        )
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(f"indexed: {n} -> {args.db}/{args.collection}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
