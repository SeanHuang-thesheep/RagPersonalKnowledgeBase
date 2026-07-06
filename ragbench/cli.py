import argparse
import os
import sys

from .evaluate import evaluate_retrieval
from .golden import gen_golden, write_golden


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="RAG 检索评测（gen 生成标注集 / run 跑指标）。")
    sub = parser.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("gen", help="从 chunk JSONL 合成中英标注集")
    g.add_argument("input", help="chunk .jsonl")
    g.add_argument("-o", "--output", help="输出 golden .jsonl（默认 <名>.golden.jsonl）")
    g.add_argument("--n", type=int, default=50)
    g.add_argument("--min-body-len", type=int, default=80)
    g.add_argument("--seed", type=int, default=0)

    r = sub.add_parser("run", help="对 Chroma 索引跑检索指标")
    r.add_argument("input", help="golden .jsonl")
    r.add_argument("--db", default="./vecdb")
    r.add_argument("--collection", default="knowledge")

    args = parser.parse_args(argv)

    try:
        if args.cmd == "gen":
            out = args.output or (os.path.splitext(args.input)[0] + ".golden.jsonl")
            rows = gen_golden(args.input, n=args.n, min_body_len=args.min_body_len, seed=args.seed)
            write_golden(rows, out)
            print(f"golden: {len(rows)} rows -> {out}", file=sys.stderr)
            return 0
        report = evaluate_retrieval(args.input, db_path=args.db, collection=args.collection)
        for bucket, d in report.items():
            print(f"[{bucket}] " + "  ".join(f"{k}={v}" for k, v in d.items()))
        return 0
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
