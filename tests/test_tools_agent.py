from pathlib import Path
from data_prep.loader import build_chunks, load_folder
from pipeline import agent, tools
from pipeline.retrieval import Retriever

RET = Retriever(build_chunks(load_folder(Path(__file__).resolve().parent.parent / "data" / "docs")))


def test_calculator_basic_and_safe():
    assert tools.calculator("(20+5)*3/4") == "18.75"
    assert tools.calculator("sqrt(144)") == "12.0"
    assert tools.calculator("2^3") == "8"
    assert tools.calculator("__import__('os').system('x')").startswith("Error")
    assert tools.calculator("1/0") == "Error: division by zero"


def test_sandbox_runs_and_blocks():
    assert tools.python_sandbox("print(sum(range(10)))") == "45"
    assert "blocked" in tools.python_sandbox("import os")
    assert tools.python_sandbox("print(open('/etc/passwd').read())").startswith("Error")
    assert "blocked" in tools.python_sandbox("print(().__class__)")
    assert "timed out" in tools.python_sandbox("while True: pass", timeout=2)


def test_router_picks_tools():
    assert agent.rule_route("calculate (20+5)*3")[0] == "calculator"
    assert agent.rule_route("python: print(1)")[0] == "python_sandbox"
    assert agent.rule_route("web: latest news about RAG")[0] == "web_search"
    assert agent.rule_route("How many days of annual leave?")[0] == "search_documents"


def test_agent_end_to_end():
    assert "18.75" in agent.run_agent(RET, "calculate (20+5)*3/4")["answer"]
    r = agent.run_agent(RET, "How many days of annual leave do employees get?")
    assert r["tool"] == "search_documents" and "20 days" in r["answer"]


def test_web_agent_uses_web_specific_answer_path(monkeypatch):
    sample = [{"title": "Trippy AI overview", "snippet": "Trippy AI was developed using Python.",
               "url": "https://example.com/trippy"}]
    monkeypatch.setattr(tools, "web_search", lambda query: sample)
    monkeypatch.setattr(agent.llm, "live", lambda: False)
    result = agent.run_agent(RET, "What programming language was used to develop Trippy AI?", force="web_search")
    assert result["tool"] == "web_search"
    assert "Python" in result["answer"]
    assert "could not find this in the documents" not in result["answer"].lower()
    assert result["trace"][-1]["count"] == 1


def test_web_agent_reports_empty_search_results(monkeypatch):
    monkeypatch.setattr(tools, "web_search", lambda query: [])
    result = agent.run_agent(RET, "web: test query")
    assert "Web search did not return any results" in result["answer"]
    assert "documents" not in result["answer"].lower()


def test_web_agent_reports_search_dependency_error(monkeypatch):
    monkeypatch.setattr(tools, "web_search", lambda query: [{
        "title": "Web search unavailable",
        "snippet": "(ModuleNotFoundError) install `duckduckgo-search` and check your internet connection.",
        "url": "",
    }])
    result = agent.run_agent(RET, "web: test query")
    assert "Web search is currently unavailable" in result["answer"]
    assert "documents" not in result["answer"].lower()
