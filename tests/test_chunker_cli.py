import json

from chunker.cli import main


def test_cli_writes_jsonl(tmp_path, capsys):
    md = tmp_path / "doc.md"
    md.write_text("## A\n\naaa\n\n## B\n\nbbb\n", encoding="utf-8")
    out = str(tmp_path / "doc.chunks.jsonl")
    rc = main([str(md), "-o", out])
    assert rc == 0
    lines = [l for l in open(out, encoding="utf-8").read().splitlines() if l]
    assert len(lines) >= 2
    assert "id" in json.loads(lines[0])
    assert "chunks:" in capsys.readouterr().err


def test_cli_missing_file_returns_error(capsys):
    rc = main(["nope.md"])
    assert rc == 1
    assert "Error" in capsys.readouterr().err
