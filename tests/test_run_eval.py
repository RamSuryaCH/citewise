import importlib.util
import json
from pathlib import Path

EVAL_SCRIPT = Path(__file__).resolve().parents[1] / "eval" / "run_eval.py"


def _load():
    spec = importlib.util.spec_from_file_location("run_eval", EVAL_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_eval_script_runs_with_mock_embedder(tmp_path, capsys):
    out = tmp_path / "report.json"
    assert _load().main(["--embedder", "mock", "--json", str(out)]) == 0
    report = json.loads(out.read_text())
    assert report["embedder"] == "mock"
    assert report["questions"] >= 20
    for key in ("hit@1", "hit@3", "mrr"):
        assert 0.0 <= report[key] <= 1.0
    assert report["hit@1"] <= report["hit@3"]
    assert "hit@1" in capsys.readouterr().out
