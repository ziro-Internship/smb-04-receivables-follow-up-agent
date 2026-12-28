"""Day 14-15: run scripted conversations with tracing and write report + traces.

Run: python evals/run_evals.py
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import yaml
from langchain_core.messages import AIMessage, HumanMessage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.graph import build_graph
from app.llm import OfflineLLM
from app.tools import example_tool, receivables_tools
from app.tracing import (
    LocalTraceCollector,
    build_run_config,
    flush_langfuse,
    is_langfuse_enabled,
)


def check(case: dict, out: dict) -> list[str]:
    problems = []
    reply = str(out["messages"][-1].content).lower()
    for word in case.get("expect_text", []):
        if word.lower() not in reply:
            problems.append(f"reply is missing '{word}'")

    tool_calls = [
        call
        for message in out["messages"]
        if isinstance(message, AIMessage)
        for call in message.tool_calls
    ]
    tool_names = [call["name"] for call in tool_calls]

    if case.get("expect_tool") and case["expect_tool"] not in tool_names:
        problems.append(f"tool {case['expect_tool']} was not called")

    if case.get("expect_tool_args") and case.get("expect_tool"):
        expected_args = case["expect_tool_args"]
        matching = [
            call for call in tool_calls if call["name"] == case["expect_tool"]
        ]
        if not matching:
            problems.append(
                f"tool {case['expect_tool']} args could not be verified"
            )
        else:
            actual_args = matching[0].get("args", {})
            for key, value in expected_args.items():
                if str(actual_args.get(key, "")).lower() != str(value).lower():
                    problems.append(
                        f"expected arg {key}={value!r}, got {actual_args.get(key)!r}"
                    )

    pending_name = (out.get("pending_action") or {}).get("name")
    if case.get("expect_pending") and pending_name != case["expect_pending"]:
        problems.append(
            f"expected to wait for approval of {case['expect_pending']}"
            f" (got {pending_name})"
        )
    if case.get("expect_not_pending") and pending_name is not None:
        problems.append(f"unexpected pending action: {pending_name}")

    return problems


def _run_case(graph, case: dict) -> tuple[dict, LocalTraceCollector, float]:
    collector = LocalTraceCollector(trace_name=f"eval:{case['id']}")
    config = build_run_config(
        thread_id=f"eval-{case['id']}",
        trace_name=f"eval:{case['id']}",
        tags=["eval", "day15"],
        metadata={"case_id": case["id"]},
        extra_callbacks=[collector],
    )

    started = time.perf_counter()
    if case.get("isolate_data"):
        orig_example = example_tool.DATA_FILE
        orig_receivables = receivables_tools.DATA_FILE
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_data = Path(tmp_dir) / "sample.json"
            shutil.copy2(orig_example, tmp_data)
            example_tool.DATA_FILE = tmp_data
            receivables_tools.DATA_FILE = tmp_data
            try:
                out = graph.invoke(
                    {"messages": [HumanMessage(content=case["say"])]},
                    config,
                )
            finally:
                example_tool.DATA_FILE = orig_example
                receivables_tools.DATA_FILE = orig_receivables
    else:
        out = graph.invoke(
            {"messages": [HumanMessage(content=case["say"])]},
            config,
        )
    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    return out, collector, latency_ms


def main() -> int:
    cases = yaml.safe_load(
        (ROOT / "evals" / "conversations.yaml").read_text(encoding="utf-8")
    )
    graph = build_graph(llm=OfflineLLM())
    langfuse_mode = (
        "enabled (Langfuse Cloud/host configured)"
        if is_langfuse_enabled()
        else "local trace collector only (LANGFUSE keys not set)"
    )

    rows, traces, passed = [], [], 0
    for case in cases:
        out, collector, latency_ms = _run_case(graph, case)
        problems = check(case, out)
        ok = not problems
        passed += ok

        summary = collector.summary()
        tools_called = summary["tool_spans"] or [
            c["name"]
            for m in out["messages"]
            if isinstance(m, AIMessage)
            for c in m.tool_calls
        ]
        pending = (out.get("pending_action") or {}).get("name")
        notes = "; ".join(problems)
        if pending and ok:
            notes = f"paused for approval: {pending}"

        rows.append(
            f"| {case['id']} | {'PASS' if ok else 'FAIL'} | "
            f"{', '.join(tools_called) or '-'} | {latency_ms:.1f} ms | {notes} |"
        )
        traces.append(
            {
                "case_id": case["id"],
                "passed": ok,
                "latency_ms": latency_ms,
                "tools_called": tools_called,
                "pending_action": pending,
                "problems": problems,
                "trace": summary,
            }
        )

    flush_langfuse()

    total = len(cases)
    rate = round(100 * passed / max(total, 1))
    avg_latency = round(
        sum(item["latency_ms"] for item in traces) / max(total, 1), 2
    )
    report = "\n".join(
        [
            "# Eval report v2",
            "",
            f"Pass rate: **{rate}%** ({passed}/{total})",
            f"Average latency: **{avg_latency:.2f} ms**",
            f"Tracing mode: **{langfuse_mode}**",
            "",
            "| Case | Result | Tools | Latency | Notes |",
            "|---|---|---|---|---|",
            *rows,
            "",
        ]
    )

    (ROOT / "evals" / "report.md").write_text(report, encoding="utf-8")
    (ROOT / "evals" / "traces.json").write_text(
        json.dumps(
            {
                "pass_rate": rate,
                "passed": passed,
                "total": total,
                "avg_latency_ms": avg_latency,
                "langfuse_enabled": is_langfuse_enabled(),
                "cases": traces,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(report)
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
