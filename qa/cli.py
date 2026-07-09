import argparse
import sys

from .ask import ask


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="RAG 问答：检索 + 生成。")
    parser.add_argument("question", help="问题")
    parser.add_argument("--db", default="./vecdb")
    parser.add_argument("--collection", default="knowledge")
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args(argv)

    try:
        res = ask(args.question, db_path=args.db, collection=args.collection, k=args.k)
    except (FileNotFoundError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(res.answer)
    if res.sources:
        print("\nSources:")
        for i, s in enumerate(res.sources, 1):
            loc = s["doc_title"]
            if s["heading_path"]:
                loc += f" › {s['heading_path']}"
            page = s["page"]
            if page not in (None, -1):
                loc += f" · p{page}"
            print(f"  [{i}] {loc} ({s['id']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
