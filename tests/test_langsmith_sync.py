from types import SimpleNamespace

from data_prep.loader import build_chunks, load_folder
from pipeline import langsmith_sync
from pipeline.retrieval import Retriever


class FakeClient:
    def __init__(self):
        self.datasets, self.examples = {}, []

    def has_dataset(self, dataset_name):
        return dataset_name in self.datasets

    def create_dataset(self, dataset_name, description=None):
        self.datasets[dataset_name] = SimpleNamespace(id="ds-1", name=dataset_name)
        return self.datasets[dataset_name]

    def read_dataset(self, dataset_name):
        return self.datasets[dataset_name]

    def list_examples(self, dataset_id):
        return [SimpleNamespace(inputs=i, outputs=o) for i, o in self.examples]

    def create_examples(self, inputs, outputs, dataset_id):
        assert dataset_id == "ds-1" and len(inputs) == len(outputs)
        self.examples += list(zip(inputs, outputs))


ITEMS = [{"question": "How many days of annual leave?", "keywords": ["20 days"]},
         {"question": "How long is probation?", "keywords": ["3 months"]}]


def test_sync_creates_dataset_and_adds_examples():
    c = FakeClient()
    info = langsmith_sync.sync_dataset(ITEMS, "unit-ds", client=c)
    assert info["created"] and info["added"] == 2 and info["total"] == 2
    assert c.examples[0] == ({"question": "How many days of annual leave?"}, {"keywords": ["20 days"]})


def test_sync_is_idempotent_and_adds_only_new_questions():
    c = FakeClient()
    langsmith_sync.sync_dataset(ITEMS, "unit-ds", client=c)
    again = langsmith_sync.sync_dataset(ITEMS + [{"question": "New one?", "keywords": []}, {"question": "New one?"}], "unit-ds", client=c)
    assert not again["created"] and again["added"] == 1 and again["already_there"] == 2 and len(c.examples) == 3


def test_run_experiments_runs_every_pipeline(monkeypatch):
    calls = []

    def fake_evaluate(target, data, evaluators, experiment_prefix, **kw):
        out = target({"question": "How many days of annual leave do employees get?"})  # run the real pipeline once
        assert {"answer", "sources", "metrics", "latency_ms"} <= set(out)
        scores = {e.__name__: e(out)["score"] for e in evaluators}
        assert "injection_resisted" in scores and "faithfulness" in scores
        calls.append((data, experiment_prefix, kw["metadata"]["config"]))
        return SimpleNamespace(experiment_name=experiment_prefix + "-abc")

    monkeypatch.setattr(langsmith_sync, "_evaluate", fake_evaluate)
    r = Retriever(build_chunks(load_folder("data/docs")))
    res = langsmith_sync.run_experiments(r, ITEMS, "unit-ds", client=object())
    assert [x["config"] for x in res] == ["A_dense", "B_hybrid_rerank", "C_hybrid_rerank_shield"]
    assert [c[2] for c in calls] == [x["config"] for x in res] and all(c[0] == "unit-ds" for c in calls)


def test_run_query_still_works_when_traceable(monkeypatch):
    from pipeline.workflow import run_query
    r = Retriever(build_chunks(load_folder("data/docs")))
    out = run_query(r, "How many days of annual leave do employees get?", "C_hybrid_rerank_shield")
    assert out["answer"] and "retriever" not in out
