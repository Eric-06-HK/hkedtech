"""Run the curriculum-layer LangGraph.

Offline rehearsal (default; the model reply is scripted, while Tool 1 read,
validation of every unit and Tool 2 Neo4j write are real):

    python -m local_develop_session_for_graphs.manual_curriculum_layer
    python -m local_develop_session_for_graphs.manual_curriculum_layer --scope all
    python -m local_develop_session_for_graphs.manual_curriculum_layer --scope factor_theorem --apply

Live advisory model review (needs OPENROUTER_API_KEY):

    python -m local_develop_session_for_graphs.manual_curriculum_layer --apply --live
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

from dotenv import load_dotenv

from src.ai_agents.curriculum_layer import run_curriculum_layer


class ScriptedCurriculumCaller:
    """Offline model reply built from the digest actually sent by the graph."""

    def __init__(self):
        self.calls = 0

    async def __call__(self, messages, node_name, *, response_format, config=None):
        self.calls += 1
        digest: dict = {}
        for message in messages:
            text = getattr(message, "content", "") or ""
            if isinstance(text, str) and "CURRICULUM DIGEST:" in text:
                digest = json.loads(text.split("CURRICULUM DIGEST:", 1)[1].strip())
                break
        units = digest.get("units") or []
        ids = ", ".join(unit["id"] for unit in units) or "none"
        value = {
            "summary": (
                "Every unit must be validated. "
                f"Scripted rehearsal: advisory review of the first {len(units)} "
                f"of {digest.get('total_units', len(units))} unit(s): {ids}."
            ),
            "concerns": ["Model reply is scripted; validation and Neo4j are real."],
        }
        meta = {
            "node": node_name,
            "model": "scripted",
            "model_requested": "scripted",
            "response_format": response_format,
            "attempts": 1,
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            "ok": True,
            "error": None,
        }
        return value, meta


def _short(text: str, limit: int = 220) -> str:
    compact = " ".join((text or "").split())
    return compact if len(compact) <= limit else compact[: limit - 1] + "…"


def _print_trace(messages: list[dict]) -> None:
    print("\nMESSAGE TRACE (State Main)")
    print("-" * 78)
    for index, message in enumerate(messages, start=1):
        label = message.get("role", "?")
        if message.get("name"):
            label = f"{label}:{message['name']}"
        calls = [
            call.get("name", "?")
            for call in (message.get("tool_calls") or [])
            if isinstance(call, dict)
        ]
        suffix = f" tool_calls={calls}" if calls else ""
        print(f"{index:2d}. [{label}]{suffix} {_short(message.get('content') or '')}")


def _print_validation(validation: dict) -> None:
    checked = validation.get("units_checked") or []
    print("\nVALIDATION (deterministic, every unit)")
    print("-" * 78)
    print(
        f"ok={validation.get('ok')} · scope={validation.get('scope')} · "
        f"units={validation.get('unit_count')} (checked={len(checked)}) · "
        f"objectives={validation.get('objective_count')} · "
        f"knowledge_nodes={validation.get('knowledge_node_count')} · "
        f"semantic_edges={validation.get('semantic_edge_count')}"
    )
    print(
        "unit types: "
        + " · ".join(
            f"{kind}={count}" for kind, count in (validation.get("type_counts") or {}).items()
        )
    )
    for unit in checked[:5]:
        mark = "ok  " if unit.get("ok") else "FAIL"
        print(
            f"  [{mark}] {unit.get('unit_id'):<26} stage={unit.get('stage'):<6} "
            f"track={unit.get('track'):<10} core={unit.get('core')} "
            f"seq={unit.get('sequence')} objectives={unit.get('objectives')}"
        )
    if len(checked) > 5:
        print(f"  ... first 5 shown; all {len(checked)} units checked")
    errors = validation.get("errors") or []
    if errors:
        print(f"\nERRORS ({len(errors)})")
        for error in errors[:20]:
            print(f"  ! {error}")


def _print_write(write_result: dict) -> None:
    print("\nWRITE (Tool 2: Neo4j)")
    print("-" * 78)
    if write_result.get("applied"):
        counts = write_result.get("counts") or {}
        print("applied=True · " + " · ".join(f"{k}={v}" for k, v in counts.items()))
    else:
        print(f"applied=False · reason={write_result.get('reason')}")


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scope", choices=["factor_theorem", "all"], default="factor_theorem"
    )
    parser.add_argument(
        "--max-units",
        type=int,
        default=5,
        help="units shown to the LLM digest (validator checks every unit)",
    )
    parser.add_argument("--apply", action="store_true", help="write to Neo4j")
    parser.add_argument("--live", action="store_true", help="use the real model")
    args = parser.parse_args()
    load_dotenv()

    live = args.live
    if live and not os.getenv("OPENROUTER_API_KEY"):
        print("OPENROUTER_API_KEY is not set; staying in offline rehearsal mode.")
        live = False

    caller = ScriptedCurriculumCaller()
    dry_run = not args.apply
    result = await run_curriculum_layer(
        scope=args.scope,
        max_units=args.max_units,
        dry_run=dry_run,
        llm_factory=None if live else (lambda tier: caller),
    )

    print("=" * 78)
    print("CURRICULUM LAYER — EDB curriculum -> input -> Agent -> Validator")
    print("=" * 78)
    print(
        f"source={result.get('source')!r} · scope={result.get('scope')!r} · "
        f"dry_run={dry_run}"
    )
    print(
        "Mode: LIVE model review."
        if live
        else "Mode: offline rehearsal — model reply scripted; EDB read, validation and Neo4j write are real."
    )
    _print_trace(result.get("messages") or [])
    _print_validation(result.get("validation") or {})
    _print_write(result.get("write_result") or {})
    for warning in result.get("warnings") or []:
        print(f"  ! {warning}")
    if result.get("error"):
        print(f"ERROR: {result['error']}")
    if dry_run and (result.get("validation") or {}).get("ok"):
        print("\nDry run only: pass --apply to write the validated curriculum to Neo4j.")

    validation = result.get("validation") or {}
    if result.get("error") or not validation.get("ok"):
        return 1
    if args.apply and not (result.get("write_result") or {}).get("applied"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
