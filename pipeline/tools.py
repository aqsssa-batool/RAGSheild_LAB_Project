"""Agent tools: calculator, sandboxed Python executor, web search.
(The document-RAG tool lives in agent.py because it needs the retriever.)"""
from __future__ import annotations
import ast, math, operator, os, subprocess, sys
from . import telemetry

# ---------------------------------------------------------------- calculator
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
        ast.USub: operator.neg, ast.UAdd: operator.pos}
_FUNCS = {"sqrt": math.sqrt, "log": math.log, "log10": math.log10, "sin": math.sin, "cos": math.cos,
          "tan": math.tan, "abs": abs, "round": round, "min": min, "max": max, "ceil": math.ceil, "floor": math.floor}
_CONST = {"pi": math.pi, "e": math.e}


def _ev(n):
    if isinstance(n, ast.Expression):
        return _ev(n.body)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
        return n.value
    if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
        a, b = _ev(n.left), _ev(n.right)
        if isinstance(n.op, ast.Pow) and abs(b) > 100:
            raise ValueError("exponent too large")
        return _OPS[type(n.op)](a, b)
    if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
        return _OPS[type(n.op)](_ev(n.operand))
    if isinstance(n, ast.Name) and n.id in _CONST:
        return _CONST[n.id]
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FUNCS and not n.keywords:
        return _FUNCS[n.func.id](*[_ev(a) for a in n.args])
    raise ValueError("unsupported expression")


def calculator(expression: str) -> str:
    """Safely evaluate a math expression, e.g. '(20+5)*3/4' or 'sqrt(144)'."""
    telemetry.record({"kind": "tool", "tool": "calculator"})
    try:
        expr = expression.strip().replace("^", "**")
        v = _ev(ast.parse(expr, mode="eval"))
        return str(round(v, 10) if isinstance(v, float) else v)
    except ZeroDivisionError:
        return "Error: division by zero"
    except Exception as e:
        return f"Error: {e}"


# ------------------------------------------------------- sandboxed code runner
_RUNNER = r'''
import ast, sys, math, statistics, builtins
code = sys.stdin.read()
BLOCK = {"open","exec","eval","compile","__import__","input","globals","locals","getattr","setattr",
         "delattr","vars","breakpoint","exit","quit","help","memoryview","dir","type","object"}
ALLOWED = ["print","range","len","sum","min","max","abs","round","sorted","enumerate","zip","list","dict",
           "set","tuple","str","int","float","bool","map","filter","any","all","reversed","pow","divmod","isinstance","repr"]
tree = ast.parse(code)
for n in ast.walk(tree):
    if isinstance(n, (ast.Import, ast.ImportFrom)):
        sys.exit("blocked: imports are not allowed (math and statistics are pre-loaded)")
    if isinstance(n, ast.Attribute) and (n.attr.startswith("_") or n.attr == "format"):
        sys.exit("blocked: attribute '%s'" % n.attr)
    if isinstance(n, ast.Name) and (n.id in BLOCK or n.id.startswith("__")):
        sys.exit("blocked: name '%s'" % n.id)
safe = {k: getattr(builtins, k) for k in ALLOWED}
exec(compile(tree, "<sandbox>", "exec"), {"__builtins__": safe, "math": math, "statistics": statistics})
'''


def _limits():  # POSIX only
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (4, 4))
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
    except Exception:
        pass


def python_sandbox(code: str, timeout: int = 5) -> str:
    """Run small Python snippets (math/statistics only, no imports/files/network) in a subprocess.
    NOTE: a teaching-grade sandbox. For untrusted production use, isolate with containers/e2b."""
    telemetry.record({"kind": "tool", "tool": "python_sandbox"})
    if len(code) > 4000:
        return "Error: code too long"
    try:
        p = subprocess.run([sys.executable, "-I", "-c", _RUNNER], input=code, capture_output=True, text=True,
                           timeout=timeout, preexec_fn=_limits if os.name == "posix" else None)
    except subprocess.TimeoutExpired:
        return f"Error: timed out after {timeout}s"
    out = (p.stdout or "").strip()
    if p.returncode != 0:
        err = (p.stderr or "").strip().splitlines()
        return "Error: " + (err[-1] if err else f"exit code {p.returncode}")
    return out[:4000] or "(no output)"


# ----------------------------------------------------------------- web search
def web_search(query: str, n: int = 3) -> list[dict]:
    """Return [{title, snippet, url}] using duckduckgo-search / ddgs when installed and online."""
    telemetry.record({"kind": "tool", "tool": "web_search"})
    try:
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS
        with DDGS() as d:
            return [{"title": r.get("title", ""), "snippet": r.get("body", ""), "url": r.get("href", "")}
                    for r in d.text(query, max_results=n)]
    except Exception as e:
        return [{"title": "Web search unavailable", "snippet": f"({type(e).__name__}) install `duckduckgo-search` and check your internet connection.", "url": ""}]
