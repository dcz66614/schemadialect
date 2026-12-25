import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from schema_dialect.cli import main  # noqa: E402


def write(tmp_path, doc):
    p = tmp_path / "schema.json"
    p.write_text(json.dumps(doc))
    return str(p)


def test_cli_strict_exit_1(tmp_path, capsys):
    path = write(tmp_path, {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "dependentRequired": {"a": ["b"]}})
    assert main([path]) == 1
    assert "STRICT forward_draft_keyword" in capsys.readouterr().out


def test_cli_clean_exit_0(tmp_path):
    path = write(tmp_path, {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "dependentRequired": {"a": ["b"]}})
    assert main([path]) == 0


def test_cli_no_dialect_exit_0(tmp_path):
    path = write(tmp_path, {"type": "object"})
    assert main([path]) == 0


def test_cli_parse_error_exit_2(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not json")
    assert main([str(p)]) == 2


def test_cli_json_output(tmp_path, capsys):
    path = write(tmp_path, {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "properties": {"x": {"$ref": "#/definitions/x", "type": "string"}}})
    assert main([path, "--json"]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["dialect"] == "draft-07"
    assert out["is_strict"] is True


def test_summary_single_source_consistency():
    summary_path = ROOT / "results" / "summary.json"
    if not summary_path.exists():
        return  # census not run yet in this checkout
    s = json.loads(summary_path.read_text())
    h = s["headline"]
    assert h["pct"] == round(100.0 * h["k"] / h["n"], 2)
    classes = s["frame"]["classes"]
    assert sum(classes.values()) == s["frame"]["entries"]
    assert classes["eligible_strict"] + classes["eligible_clean"] == h["n"]
    assert classes["eligible_strict"] == h["k"]
    assert len(s["strict_entries"]) == h["k"]


def test_analyze_rerun_preserves_audit():
    # analyze.py re-embeds results/manual_audit.json; running it must
    # not drop the audit summary from summary.json.
    if not (ROOT / "results" / "manual_audit.json").exists():
        return
    subprocess.run([sys.executable, str(ROOT / "scripts" / "analyze.py")],
                   check=True, capture_output=True, text=True)
    s = json.loads((ROOT / "results" / "summary.json").read_text())
    assert "audit" in s


def test_cli_non_object_root_exit_2(tmp_path):
    p = tmp_path / "arr.json"
    p.write_text("[]")
    assert main([str(p)]) == 2


def test_cli_witness_truncation_notice(tmp_path, capsys):
    props = {f"p{i}": {"$ref": "#/definitions/x", "type": "string"}
             for i in range(25)}
    path = write(tmp_path, {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "properties": props})
    assert main([path]) == 1
    out = capsys.readouterr().out
    assert "and 5 more site(s) omitted" in out
