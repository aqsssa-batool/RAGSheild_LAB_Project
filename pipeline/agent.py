"""Tool-using agent. Routes a question to: calculator | python_sandbox | web_search | search_documents (RAG).
With a live LLM it uses LangChain tool-calling; offline it uses a transparent rule-based router.
Everything coming back from the web is untrusted and passes through the shield."""
from __future__ import annotations
import re
from . import llm, tools
from .retrieval import Retriever
from .shield import sanitize
from .workflow import run_query

_MATH = re.compile(r"^(?:calc(?:ulate)?|compute|what is|what's)?\s*[:\-]?\s*([\d\s\.\+\-\*/\(\)\^%,]+|(?:sqrt|log|sin|cos|tan|abs|round|min|max)\(.*\).*)\??$", re.I)


def rule_route(question: str) -> tuple[str, str]:
    q = question.strip()
    low = q.lower()
    m = re.search(r"```(?:python)?\n?(.*?)```", q, re.S)
    if m:
        return "python_sandbox", m.group(1).strip()
    if low.startswith(("python:", "run python:", "code:")):
        return "python_sandbox", q.split(":", 1)[1].strip()
    if low.startswith(("web:", "search web:", "google ", "search the web for ")) or any(w in low for w in ("latest news", "news about", "today's", "current price")):
        return "web_search", re.sub(r"^(web:|search web:|google |search the web for )", "", q, flags=re.I).strip()
    m = _MATH.match(q)
    if m and re.search(r"\d", m.group(1)):
        return "calculator", m.group(1).strip().rstrip("?")
    return "search_documents", q


def _llm_route(question: str) -> tuple[str, str] | None:
    """LangChain tool-calling router (only when a live LLM is configured)."""
    try:
        from langchain_core.tools import StructuredTool
        lc_tools = [
            StructuredTool.from_function(tools.calculator, name="calculator", description="Evaluate a math expression."),
            StructuredTool.from_function(tools.python_sandbox, name="python_sandbox", description="Run a short Python snippet (math/statistics only)."),
            StructuredTool.from_function(lambda query: query, name="web_search", description="Search the web for current information."),
            StructuredTool.from_function(lambda question: question, name="search_documents", description="Answer from the uploaded documents (default)."),
        ]
        msg = llm.chat_model().bind_tools(lc_tools).invoke(question)
        if msg.tool_calls:
            call = msg.tool_calls[0]
            arg = next(iter(call["args"].values()), question)
            return call["name"], str(arg)
    except Exception:
        return None
    return None


TOOLS = ("search_documents", "calculator", "python_sandbox", "web_search")


def run_agent(retriever: Retriever, question: str, force: str | None = None) -> dict:
    """force = one of TOOLS to skip the router (e.g. always answer from the uploaded documents)."""
    if force in TOOLS:
        route = (force, question)
    else:
        route = (_llm_route(question) if llm.live() else None) or rule_route(question)
    tool, arg = route
    trace = [{"step": "route", "tool": tool, "input": arg, "router": "manual" if force in TOOLS else ("llm" if llm.live() else "rules")}]
    if tool == "calculator":
        out = tools.calculator(arg)
        answer = f"{arg} = {out}" if not out.startswith("Error") else out
    elif tool == "python_sandbox":
        out = tools.python_sandbox(arg)
        answer = out
    elif tool == "web_search":
        results = tools.web_search(arg)
        # Search-result text is untrusted. Sanitize each field before it reaches the model/UI.
        safe_results = []
        for item in results:
            title, _ = sanitize(str(item.get("title", "")))
            snippet, findings = sanitize(str(item.get("snippet", "")))
            safe_results.append({
                "title": title, "snippet": snippet, "url": str(item.get("url", "")),
                "shield_findings": [f.rule for f in findings],
            })
        trace.append({"step": "web_results", "count": len(safe_results), "results": safe_results})
        answer = llm.generate_from_web(arg, safe_results)
        out = answer
    else:
        r = run_query(retriever, arg, "C_hybrid_rerank_shield")
        trace.append({"step": "rag", "sources": r["sources"], "metrics": r["metrics"]})
        answer, out = r["answer"], r["answer"]
    return {"tool": tool, "input": arg, "answer": answer, "trace": trace}
