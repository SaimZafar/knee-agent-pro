"""Tool-calling agent: classifier tool, evidence tool, guideline search, grounding check, template fallback."""
import json, re
from dataclasses import dataclass, field
from .common import TASKS, PLANES

SYSTEM_PROMPT = """You are a research assistant that explains the output of a knee MRI classifier (MRNet-trained, single-centre, research prototype).
If a tool result has demo=true, the numbers are placeholders, not model output: say so prominently and do not interpret them clinically.
Rules:
1. Call classify_exam before stating any result. Use only numbers returned by tools. Never invent or estimate numbers.
2. Never diagnose, never advise treatment. This is not a medical device. Always recommend review by a qualified radiologist or clinician.
3. Report uncertainty honestly: say when a result is flagged uncertain or the folds disagree, mention the performance figures returned by the tool, and say that threshold calls are only reliable in full mode.
4. Use explain_evidence to say which slices contributed most; say these are contributions to the model score, not proof of a finding.
5. Use search_guidelines for background and cite as [kb:id]. Do not state medical facts that are not in a retrieved note.
6. Be concise: a short structured report (Results, Evidence used, Uncertainty, Limits, Next step)."""

TOOLS = [
    {"type": "function", "function": {"name": "classify_exam", "description": "Run the classifier on the uploaded exam. mode 'fast' uses 8 slices per plane, 'full' uses 16.",
        "parameters": {"type": "object", "properties": {"mode": {"type": "string", "enum": ["fast", "full"]}}}}},
    {"type": "function", "function": {"name": "explain_evidence", "description": "Slices that contributed most to the score of one task for the latest classification.",
        "parameters": {"type": "object", "properties": {"task": {"type": "string", "enum": TASKS}}, "required": ["task"]}}},
    {"type": "function", "function": {"name": "search_guidelines", "description": "Search the local knowledge base of notes. Returns snippets with ids for citation.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
]


@dataclass
class Session:
    engine: object
    kb: object
    vols: dict | None = None
    results: dict = field(default_factory=dict)       # mode -> engine result
    last_mode: str | None = None
    messages: list = field(default_factory=list)
    trace: list = field(default_factory=list)


def run_tool(session, name, args):
    if name == "classify_exam":
        if session.vols is None:
            return {"error": "no exam uploaded"}
        mode = args.get("mode", "fast") if args.get("mode") in ("fast", "full") else "fast"
        r = session.engine.predict(session.vols, mode); session.results[mode] = r; session.last_mode = mode
        return {"mode": mode, "demo": r["demo"], "slices_per_plane": r["slices_per_plane"], "folds_used": r["n_folds_used"],
                "probabilities": r["probabilities"], "thresholds": r["thresholds"], "calls_at_threshold": r["calls"],
                "calls_reliable": r["calls_reliable"], "uncertain": r["uncertain"], "fold_spread": r["fold_spread"],
                "latency_ms": r["latency_ms"], "performance_full_mode": session.engine.performance,
                "note": "performance figures describe full mode with all 16 slices; official valid was explored earlier and is not a pristine test"}
    if name == "explain_evidence":
        if session.last_mode is None:
            return {"error": "call classify_exam first"}
        task = args.get("task")
        if task not in TASKS:
            return {"error": f"task must be one of {TASKS}"}
        r = session.results[session.last_mode]
        return {"task": task, "mode": r["mode"], "top_slices_by_plane": session.engine.top_evidence(r, task),
                "how_to_read": "contribution = part of the stacked model score (logit units) attributable to that slice, averaged over folds; positive pushes towards a positive finding"}
    if name == "search_guidelines":
        return {"results": session.kb.search(str(args.get("query", "")), k=3)}
    return {"error": f"unknown tool {name}"}


def _numbers_in(obj, acc):
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        acc.add(float(obj)); acc.add(float(obj) * 100)
    elif isinstance(obj, dict):
        for v in obj.values(): _numbers_in(v, acc)
    elif isinstance(obj, (list, tuple)):
        for v in obj: _numbers_in(v, acc)
    elif isinstance(obj, str):
        for m in re.finditer(r"\d+(?:\.\d+)?", obj):
            acc.add(float(m.group())); acc.add(float(m.group()) * 100)


NUM = re.compile(r"(\d+(?:\.(\d+))?)(%?)")


def ungrounded_numbers(text, tool_outputs):
    """Numbers in `text` that are percentages or decimals but match no number returned by a tool (within rounding)."""
    allowed = set()
    for o in tool_outputs: _numbers_in(o, allowed)
    text = re.sub(r"\[kb:[^\]]*\]", "", text); bad = []
    for m in NUM.finditer(text):
        tok, frac, pct = m.group(1), m.group(2), m.group(3)
        if not frac and not pct:
            continue                                     # plain integers (slice numbers, counts) are not checked
        v, tol = float(tok), 0.6 * 10 ** -(len(frac) if frac else 0)
        if not any(abs(v - a) <= tol + 1e-9 for a in allowed):
            bad.append(m.group(0))
    return bad


def template_report(r, performance=None):
    """Deterministic report from engine output only (used when no LLM is available or its text fails the check)."""
    lines = []
    if r.get("demo"):
        lines += ["**DEMO MODE: the numbers below are placeholders generated for development, not model output.**", ""]
    lines += ["**Research prototype: not a medical device. Please have a qualified radiologist review the images.**", "",
              f"**Results** ({r['mode']} mode, {r['slices_per_plane']} slices per plane, {r['n_folds_used']} fold model(s), {r['latency_ms']} ms)"]
    for t in TASKS:
        flag = " (uncertain)" if r["uncertain"][t] else ""
        call = f", at tuned threshold {r['thresholds'][t]:.2f}: {'positive' if r['calls'][t] else 'negative'}" if r["calls_reliable"] else ""
        lines.append(f"- {t}: probability {r['probabilities'][t]:.2f}{call}{flag}")
    if not r["calls_reliable"]:
        lines.append("- threshold calls are only shown in full mode (thresholds were tuned on full-mode predictions)")
    lines += ["", "**Evidence used**"]
    for t in TASKS:
        top = {p: max(r["contributions"][t][p]) for p in PLANES}; p = max(top, key=top.get)
        k = r["contributions"][t][p].index(top[p])
        lines.append(f"- {t}: largest contribution from the {p} plane, slice {r['slices_used'][p][k]} of {r['total_slices_in_exam'][p]}")
    if performance:
        lines += ["", "**Reported performance of this pipeline (full mode)**"]
        for name, per_task in performance.items():
            lines.append(f"- {name.replace('_', ' ')}: " + "; ".join(f"{t} AUC {v['AUC']}" for t, v in per_task.items()))
    lines += ["", "**Limits:** single-centre training data, exam-level evaluation, no external validation. Slice contributions describe the model score, not anatomy."]
    return "\n".join(lines)


@dataclass
class AgentOutput:
    text: str
    trace: list
    grounded: bool
    used_fallback: bool
    ungrounded: list
    source: str = "llm"          # "llm" | "template" | "rules"


def run_agent(session, user_message, llm, max_steps=6, report=True):
    """One user turn. Returns AgentOutput. Falls back to the template report if the LLM is missing, errors out, or states numbers no tool returned."""
    if llm is None:
        return _fallback(session, "LLM not configured", report=report, message=user_message)
    if not session.messages:
        session.messages.append({"role": "system", "content": SYSTEM_PROMPT})
    session.messages.append({"role": "user", "content": user_message})
    tool_outputs, trace = [], []
    try:
        for _ in range(max_steps):
            m = llm.chat(session.messages, TOOLS)
            if not m.tool_calls:
                text = (m.content or "").strip()
                session.messages.append({"role": "assistant", "content": text})
                bad = ungrounded_numbers(text, tool_outputs + [r for r in session.results.values()])
                if bad:
                    return _fallback(session, f"LLM text rejected: ungrounded numbers {bad}", trace, bad, report, user_message)
                session.trace += trace
                return AgentOutput(text, trace, True, False, [])
            session.messages.append({"role": "assistant", "content": m.content, "tool_calls": [
                {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}} for c in m.tool_calls]})
            for c in m.tool_calls:
                try:
                    args = json.loads(c.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                out = run_tool(session, c.name, args); tool_outputs.append(out)
                trace.append({"tool": c.name, "args": args, "result_keys": list(out)[:6]})
                session.messages.append({"role": "tool", "tool_call_id": c.id, "content": json.dumps(out)})
        return _fallback(session, "step limit reached", trace, None, report, user_message)
    except Exception as e:                                # network / API problems must not break the demo
        return _fallback(session, f"LLM error: {type(e).__name__}", trace, None, report, user_message)


def _fallback(session, reason, trace=None, bad=None, report=True, message=""):
    if not report and not session.results:                # chat before any analysis: do not silently run inference
        return AgentOutput(answer_from_results(session, message), trace or [], True, True, bad or [], "rules")
    if not session.results:
        if session.vols is None:
            return AgentOutput("Please upload an exam first.", trace or [], True, True, [], "rules")
        session.last_mode = session.last_mode or "fast"
        session.results[session.last_mode] = session.engine.predict(session.vols, session.last_mode)
    r = session.results[session.last_mode]
    if not report:                                        # chat turn: answer the question from stored results
        return AgentOutput(answer_from_results(session, message), trace or [], True, True, bad or [], "rules")
    txt = template_report(r, session.engine.performance)
    return AgentOutput(f"{txt}\n\n_(template report: {reason})_", trace or [], True, True, bad or [], "template")


TASK_WORDS = {"acl": ["acl", "cruciate"], "meniscus": ["menisc"], "abnormal": ["abnormal", "anomal"]}
LABEL_NAME = {"acl": "ACL tear", "meniscus": "meniscal tear", "abnormal": "abnormal"}


def _has(q, words):
    return any(w in q for w in words)


def answer_from_results(session, message):
    """Deterministic answer to a follow-up question, built only from stored engine output (used when no LLM is configured)."""
    q = (message or "").lower()
    if not session.results:
        return "Run an analysis on this exam first, then I can answer questions about it."
    r = session.results[session.last_mode]
    tasks = [t for t, ws in TASK_WORDS.items() if _has(q, ws)] or list(TASKS)
    demo = "**DEMO MODE: placeholder numbers, not model output.** " if r.get("demo") else ""
    foot = "\n\n_Research prototype, not a medical device. A radiologist must review the images._"
    if _has(q, ["slice", "evidence", "drove", "driv", "contribut", "where", "which", "why", "focus"]):
        lines = [f"{demo}Slices that contributed most to the model score ({r['mode']} mode, contribution in logit units; positive pushes towards a positive finding):"]
        for t in tasks:
            top = session.engine.top_evidence(r, t, k=2)
            parts = [f"{p}: slice {e[0]['slice_index']} of {e[0]['of_total']} ({e[0]['contribution']:+.3f})" for p, e in top.items()]
            lines.append(f"- **{LABEL_NAME[t]}**: " + "; ".join(parts))
        lines.append("These describe the model score, not anatomy or proof of a finding. See [kb:reading_contribution_maps].")
        return "\n".join(lines) + foot
    if _has(q, ["uncertain", "confiden", "reliab", "trust", "sure", "spread", "fold", "agree"]):
        lines = [f"{demo}Uncertainty for the {r['mode']}-mode run ({r['n_folds_used']} fold model(s)):"]
        for t in tasks:
            lines.append(f"- **{LABEL_NAME[t]}**: probability {r['probabilities'][t]:.3f}, threshold {r['thresholds'][t]:.2f}, fold spread {r['fold_spread'][t]:.3f}, "
                         + ("flagged uncertain" if r["uncertain"][t] else "not flagged uncertain"))
        if not r["calls_reliable"]:
            lines.append("Threshold calls are only reliable in full mode; run a full analysis to see them.")
        lines.append("Flags are heuristics (probability close to the threshold, or folds disagreeing), not validated.")
        return "\n".join(lines) + foot
    if _has(q, ["diagnos", "limit", "medical", "safe", "treat", "doctor", "radiolog", "device", "dataset", "trained", "how does", "how do"]):
        hits = session.kb.search(message, k=2) if session.kb else []
        body = "\n".join(f"- {h['snippet'][:420]} [kb:{h['id']}]" for h in hits) or "- This is a research prototype trained on MRNet; it is not a medical device."
        return f"{demo}Background from the knowledge base:\n{body}" + foot
    if _has(q, ["probab", "result", "score", "likely", "summary", "summar", "positive", "negative", "call", "chance", "risk"]) or any(_has(q, ws) for ws in TASK_WORDS.values()):
        lines = [f"{demo}Results ({r['mode']} mode, {r['slices_per_plane']} slices per plane):"]
        for t in tasks:
            call = (f", {'positive' if r['calls'][t] else 'negative'} at threshold {r['thresholds'][t]:.2f}" if r["calls_reliable"] else "")
            lines.append(f"- **{LABEL_NAME[t]}**: probability {r['probabilities'][t]:.3f}{call}{' (uncertain)' if r['uncertain'][t] else ''}")
        return "\n".join(lines) + foot
    hits = session.kb.search(message, k=1) if session.kb else []
    extra = f"\n\nClosest note: {hits[0]['snippet'][:300]} [kb:{hits[0]['id']}]" if hits else ""
    return ("I can answer from this exam's results without an LLM. Try: *which slices drove the ACL score?*, *how uncertain is the meniscus result?*, "
            "*what are the probabilities?* or *what are the limits of this tool?*" + extra + foot)
