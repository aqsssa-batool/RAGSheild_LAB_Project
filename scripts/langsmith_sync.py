"""Create/update the LangSmith dataset from data/eval_questions.json (and optionally run A/B/C experiments).

    python scripts/langsmith_sync.py                    # dataset only
    python scripts/langsmith_sync.py --experiments      # dataset + one experiment per pipeline
    python scripts/langsmith_sync.py --name my-dataset --questions path/to/questions.json
"""
import argparse, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

from data_prep.loader import build_chunks, load_eval, load_folder
from pipeline import langsmith_sync
from pipeline.retrieval import Retriever


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default=langsmith_sync.DEFAULT_DATASET)
    ap.add_argument("--questions", default=str(ROOT / "data" / "eval_questions.json"))
    ap.add_argument("--docs", default=str(ROOT / "data" / "docs"))
    ap.add_argument("--experiments", action="store_true", help="also run one experiment per pipeline")
    a = ap.parse_args()
    if not langsmith_sync.configured():
        sys.exit("LANGSMITH_API_KEY is not set (put it in .env).")
    items = load_eval(Path(a.questions))
    info = langsmith_sync.sync_dataset(items, a.name)
    print(f"Dataset '{info['dataset']}': {'created' if info['created'] else 'updated'}, +{info['added']} new, {info['total']} total")
    if a.experiments:
        retriever = Retriever(build_chunks(load_folder(a.docs)))
        for e in langsmith_sync.run_experiments(retriever, items, a.name, progress=print):
            print(f"  {e['config']} -> {e['experiment']}")


if __name__ == "__main__":
    main()
