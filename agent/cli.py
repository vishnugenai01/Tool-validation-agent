from __future__ import annotations

import argparse

from langchain_core.messages import HumanMessage

from .graph import build_graph


def ask(app, thread_id: str, text: str) -> str:
    out = app.invoke(
        {"messages": [HumanMessage(content=text)]},
        {"configurable": {"thread_id": thread_id}},
    )
    return out["messages"][-1].content


def main() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    parser = argparse.ArgumentParser()
    parser.add_argument("--thread", default="demo", help="conversation/thread id")
    args = parser.parse_args()

    app = build_graph()
    print(f"Thread '{args.thread}' (type 'exit' to quit)")
    while True:
        text = input("you> ").strip()
        if text.lower() in {"exit", "quit"}:
            break
        if text:
            print("bot>", ask(app, args.thread, text))


if __name__ == "__main__":
    main()