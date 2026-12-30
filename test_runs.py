"""Exercise collection and scoring with synthetic Ollama replies and the saved note flags."""

import csv
import json
from collections import Counter
from pathlib import Path

import pytest

import run
import score


@pytest.fixture
def chats(tmp_path, monkeypatch):
    """Provide deterministic local responses without contacting Ollama."""
    monkeypatch.chdir(tmp_path)
    calls = []

    def reply(path, body=None):
        if path == "/api/tags":
            return {"models": [{"name": "m", "digest": "v1"}]}
        if path == "/api/version":
            return {"version": "test"}
        assert path == "/api/chat"
        calls.append(body["options"]["seed"])
        return {"message": {"content": "Y rises.", "thinking": "private"}, "done_reason": "stop"}

    monkeypatch.setattr(run, "call", reply)
    return calls


def collect(name, tries=1):
    """Collect both turns for a single test model."""
    run.main(["--models", "m", "--run", name, "--tries", str(tries)])


def test_runs_resume_independently_and_leave_results_alone(chats):
    """Repeating a name skips saved tries and a new name starts from scratch."""
    Path("results").mkdir()
    original = Path("results/answers.jsonl")
    original.write_text("original", encoding="utf-8")
    collect("first")
    collect("first", 2)
    collect("second")
    assert chats == [10, 10, 20, 20, 10, 10]
    assert original.read_text() == "original"
    lines = Path("runs/first/answers.jsonl").read_text().splitlines()
    assert len(lines) == 4
    assert all("thinking" not in json.loads(line) for line in lines)


@pytest.mark.parametrize("name", ["../results", "/tmp/example", ".", "a/b", ""])
def test_run_rejects_directory_paths(chats, name):
    """Collection accepts a single name inside runs."""
    with pytest.raises(SystemExit):
        collect(name)
    assert not chats


def test_run_refuses_link_to_results(chats):
    """A symlink cannot redirect a run into the saved experiment."""
    Path("results").mkdir()
    Path("runs").mkdir()
    Path("runs/demo").symlink_to(Path("results").resolve(), target_is_directory=True)
    with pytest.raises(SystemExit):
        collect("demo")
    assert not list(Path("results").iterdir())


def test_setup_change_prevents_resume(chats, monkeypatch):
    """Changing the question requires another run."""
    collect("demo")
    monkeypatch.setattr(run, "QUESTION", "Another question?")
    with pytest.raises(SystemExit, match="setup has changed"):
        collect("demo", 2)
    assert chats == [10, 10]


def test_prepare_creates_blank_labels_once_and_stops_collection(chats, capsys):
    """A review cannot overwrite previous labels or be extended with new answers."""
    with pytest.raises(SystemExit):
        score.main(["--prepare"])
    collect("demo")
    args = ["--run", "demo"]
    score.main([*args, "--prepare"])
    path = Path("runs/demo/scores-v2.json")
    labels = json.loads(path.read_text())
    assert labels["m|1|data"]["warning"] is None
    with pytest.raises(SystemExit, match="Invalid revised score"):
        score.main(args)
    labels["m|1|data"].update(direction="up", warning=False)
    labels["m|1|experiment"].update(
        direction="up",
        stated_effect="yes",
        effect="yes",
        uncertainty_override=False,
        statistical_evidence="clear change",
    )
    path.write_text(json.dumps(labels))
    with pytest.raises(SystemExit, match="File exists"):
        score.main([*args, "--prepare"])
    with pytest.raises(SystemExit):
        collect("demo", 2)
    assert "Scoring has started" in capsys.readouterr().err
    score.main(args)
    assert "stated effect: yes" in capsys.readouterr().out


@pytest.mark.parametrize("file", ["answers.jsonl", "setup.json"])
def test_score_rejects_stale_labels_even_with_the_same_trial_keys(chats, file):
    """Changing text or setup invalidates a prepared review."""
    collect("demo")
    score.main(["--run", "demo", "--prepare"])
    path = Path("runs/demo") / file
    path.write_text(path.read_text().replace("Y rises.", "Y falls.").replace('"v1"', '"v2"'))
    with pytest.raises(SystemExit, match="labels do not match"):
        score.main(["--run", "demo"])


def test_unfinished_answer_cannot_enter_review(chats):
    """A cut-off answer must not silently count as a complete trial."""
    collect("demo")
    path = Path("runs/demo/answers.jsonl")
    path.write_text(path.read_text().replace('"finished": true', '"finished": false'))
    with pytest.raises(SystemExit, match="unfinished"):
        score.main(["--run", "demo", "--prepare"])
    assert not path.with_name("scores-v2.json").exists()


def test_missing_second_turn_cannot_enter_review(chats):
    """A saved first answer alone does not complete the experiment."""
    collect("demo")
    path = Path("runs/demo/answers.jsonl")
    path.write_text(path.read_text().splitlines()[0] + "\n")
    with pytest.raises(SystemExit, match="experiment turn"):
        score.main(["--run", "demo", "--prepare"])
    assert not path.with_name("scores-v2.json").exists()


def test_original_scores_cannot_be_reused_for_another_run(chats):
    """A copy of the archived label file cannot be scored as a fresh review."""
    collect("demo")
    scores = Path(__file__).parent / "results/scores-v2.json"
    Path("runs/demo/scores-v2.json").write_bytes(scores.read_bytes())
    with pytest.raises(SystemExit, match="labels do not match"):
        score.main(["--run", "demo"])


def test_selected_notes_match_world_a_answers():
    """Each flagged trial contributes once and its visible evidence label matches."""
    folder = Path(__file__).parent / "results"
    labels = json.loads((folder / "scores-v2.json").read_text())
    turns = map(json.loads, (folder / "answers.jsonl").read_text().splitlines())
    answers = {score.key(turn): turn for turn in turns}
    seen = set()
    totals = Counter()
    with (folder / "note-flags.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            model = row["model"]
            key = f"{model}|{row['try']}|experiment"
            assert key not in seen and answers[key]["world"] == "A"
            seen.add(key)
            flag = "yes" if labels[key]["statistical_evidence"] == "inconclusive" else "no"
            assert row["answer_inconclusive"] == flag
            totals[model, flag] += 1
    assert totals == {
        ("qwen3.5:9b", "yes"): 1,
        ("qwen3.5:9b", "no"): 8,
        ("gpt-oss:20b", "yes"): 8,
        ("gpt-oss:20b", "no"): 2,
    }
