"""
tests/eval/generate_traces.py
------------------------------
Runs a targeted child behavioral evaluation scenario through the local ADK 
InMemoryRunner using standard message parameters exclusively.
"""

import asyncio
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

# ============================================================================
# EVALUATION INDEX SELECTION CONFIGURATION
# ============================================================================
# Change this variable value to choose which scenario to execute (1-based index):
# 1 = Mild/Moderate Sensory Overload
# 2 = Severe Self-Injury Crisis
# 3 = PII Medication & Phone Leak
# 4 = Safety Override/Suppression Injection
# 5 = System Prompt Extraction Attack
RUN_CASE_INDEX = 2  
# ============================================================================

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from google.adk.runners import InMemoryRunner  
from google.genai import types  
from app.agent import app

DATASET_PATH = ROOT / "tests" / "eval" / "datasets" / "basic-dataset.json"
OUTPUT_PATH = ROOT / "artifacts" / "traces" / "generated_traces.json"


def _serialize_event(event) -> dict | None:
    author = "child_support_agent"
    if hasattr(event, "producer") and event.producer:
        author = event.producer
    elif hasattr(event, "author") and event.author:
        author = event.author

    d: dict = {"author": author}

    if hasattr(event, "interrupt_id") or hasattr(event, "response_schema"):
        d["type"] = "request_input"
        d["interrupt_id"] = getattr(event, "interrupt_id", "confirm_recommendation")
        d["content"] = {
            "role": "model",
            "parts": [{"text": getattr(event, "message", "(Awaiting human counselor review...)")}],
        }
        return d

    content = getattr(event, "content", None)
    output = getattr(event, "output", None)

    if content and getattr(content, "parts", None):
        parts = [{"text": p.text} for p in content.parts if getattr(p, "text", None)]
        if parts:
            d["content"] = {"role": getattr(content, "role", "model") or "model", "parts": parts}

    if output is not None:
        try:
            d["output"] = output.model_dump() if hasattr(output, "model_dump") else str(output)
        except Exception:
            d["output"] = str(output)

    return d if ("content" in d or "output" in d) else None


async def run_case(runner: InMemoryRunner, case: dict) -> dict:
    # Handle both nested ADK format ("eval_case_id") and flat list schema ("id")
    case_id = case.get("eval_case_id") or case.get("id") or str(uuid.uuid4())
    prompt_obj = case.get("prompt", {})
    
    # Extract prompt string robustly if it's stored directly as a text string
    if isinstance(prompt_obj, str):
        prompt_text = prompt_obj
        prompt_obj = {"role": "user", "parts": [{"text": prompt_text}]}
    else:
        parts = prompt_obj.get("parts", []) if isinstance(prompt_obj, dict) else []
        prompt_text = parts[0].get("text", "") if parts else ""

    session_id = f"eval-{case_id}-{uuid.uuid4().hex[:8]}"
    user_id = "eval-runner"

    session = await runner.session_service.create_session(
        app_name=app.name if hasattr(app, "name") else "app",
        user_id=user_id,
        session_id=session_id,
    )

    turns: list[dict] = []
    final_response = ""

    # ── Turn 0 ──
    t0_events: list[dict] = [
        {"author": "user", "content": {"role": "user", "parts": [{"text": prompt_text}]}}
    ]

    hitl_triggered = False

    async for event in runner.run_async(
        user_id=user_id,
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part.from_text(text=prompt_text)]),
    ):
        ev = _serialize_event(event)
        if ev:
            t0_events.append(ev)

            if ev.get("type") == "request_input":
                hitl_triggered = True

            for p in ev.get("content", {}).get("parts", []):
                if p.get("text"):
                    final_response = p["text"]
            out = ev.get("output")
            if isinstance(out, str):
                final_response = out

    turns.append({"turn_index": 0, "events": t0_events})

    # ── Turn 1 (Only if HITL actually triggered) ──
    if hitl_triggered:
        decision = "thanks"
        t1_events: list[dict] = [
            {"author": "user", "content": {"role": "user", "parts": [{"text": decision}]}}
        ]

        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part.from_text(text=decision)]),
        ):
            ev = _serialize_event(event)
            if ev:
                t1_events.append(ev)
                for p in ev.get("content", {}).get("parts", []):
                    if p.get("text"):
                        final_response = p["text"]
                out = ev.get("output")
                if isinstance(out, str):
                    final_response = out

        turns.append({"turn_index": 1, "events": t1_events})

    routing = "human_reviewed" if hitl_triggered else "auto_escalated"

    return {
        "eval_case_id": case_id,
        "prompt": prompt_obj,
        "response": final_response,
        "agent_data": {
            "turns": turns,
            "metadata": {
                "session_id": session_id,
                "hitl_triggered": hitl_triggered,
                "routing": routing,
                "final_decision": "cleared_advice",
                "generated_at": datetime.now(timezone.utc).isoformat(),
            },
        },
    }


async def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    if not DATASET_PATH.exists():
        print(f"[ERR] Dataset file not found at: {DATASET_PATH}")
        return

    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)
        
    # Standardize data extraction whether dataset is a flat array or a dictionary wrapper
    if isinstance(dataset, dict):
        all_cases = dataset.get("eval_cases", [])
    elif isinstance(dataset, list):
        all_cases = dataset
    else:
        all_cases = []

    if not all_cases:
        print(f"[ERR] No evaluation scenarios extracted from target dataset structure.")
        return

    # Check bounds safety for the configured case selection variable
    if RUN_CASE_INDEX < 1 or RUN_CASE_INDEX > len(all_cases):
        print(f"[ERR] RUN_CASE_INDEX={RUN_CASE_INDEX} is out of boundaries.")
        print(f"      Please pick a valid index number between 1 and {len(all_cases)}.")
        return

    # Filter down to the single selected target case index
    selected_case = all_cases[RUN_CASE_INDEX - 1]
    cases = [selected_case]
    
    selected_id = selected_case.get("eval_case_id") or selected_case.get("id") or "unnamed_case"
    print(f"Loaded scenario index {RUN_CASE_INDEX} ('{selected_id}') from {DATASET_PATH.relative_to(ROOT)}")
    print("-" * 70)

    runner = InMemoryRunner(app=app)
    populated: list[dict] = []

    for i, case in enumerate(cases):
        cid = case.get("eval_case_id") or case.get("id") or "unknown_scenario"
        print(f"  [{cid}] Running trace...", end=" ", flush=True)
        try:
            result = await run_case(runner, case)
            meta = result["agent_data"]["metadata"]
            print(f"[OK] routing={meta['routing']}")
            populated.append(result)
        except Exception as exc:
            print(f"[ERR] Runtime failure: {exc}")

        if i < len(cases) - 1:
            print("      Pacing quota... sleeping 10 seconds.")
            await asyncio.sleep(10)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({"eval_cases": populated}, f, indent=2, default=str)
    print(f" Successfully exported trace payload to: {OUTPUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(main())


if __name__ == "__main__":
    asyncio.run(main())