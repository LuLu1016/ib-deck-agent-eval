"""Model-agnostic agent loop over OpenRouter (or a mock), with trajectory logging."""
import copy, json, os, time

import requests

from harness.prompt import system_prompt, task_message
from harness.tools import TOOL_SCHEMAS, Workspace
from harness.grader import parse_answer

MAX_STEPS = 25
LOOP_REPEATS = 3
URL = "https://openrouter.ai/api/v1/chat/completions"


def load_key():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for line in open(os.path.join(root, ".env")):
        if line.startswith("OPENROUTER_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("OPENROUTER_API_KEY missing in .env")


class OpenRouterClient:
    def __init__(self, model, extra=None, max_tokens=16000):
        self.model, self.extra, self.max_tokens = model, extra or {}, max_tokens
        self.key = load_key()
        self.anthropic = model.startswith("anthropic/")

    def _with_cache(self, messages):
        """Anthropic needs explicit cache breakpoints: system prompt + the latest message."""
        if not self.anthropic:
            return messages
        msgs = copy.deepcopy(messages)
        for i in [0, len(msgs) - 1]:
            m = msgs[i]
            if isinstance(m.get("content"), str) and m["content"]:
                m["content"] = [{"type": "text", "text": m["content"], "cache_control": {"type": "ephemeral"}}]
        return msgs

    def chat(self, messages, tools):
        body = {"model": self.model, "messages": self._with_cache(messages), "tools": tools,
                "max_tokens": self.max_tokens, "usage": {"include": True}, **self.extra}
        last = None
        for attempt in range(4):
            try:
                r = requests.post(URL, headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
                                                "X-Title": "comps-eval"}, json=body, timeout=600)
                j = r.json()
                if r.status_code == 200 and j.get("choices"):
                    ch = j["choices"][0]
                    return ch["message"], j.get("usage") or {}, {"provider": j.get("provider"), "finish": ch.get("finish_reason"),
                                                                   "id": j.get("id"), "model": j.get("model")}
                last = f"HTTP {r.status_code}: {json.dumps(j)[:500]}"
                if r.status_code in (400, 401, 402, 403, 404):
                    break  # not retryable
            except (requests.RequestException, ValueError) as e:
                last = f"{type(e).__name__}: {e}"
            time.sleep(5 * (attempt + 1))
        raise RuntimeError(last)


def clean_assistant(msg):
    """Keep only what should be sent back to the API (incl. reasoning_details some providers require)."""
    out = {"role": "assistant", "content": msg.get("content") or ""}
    if msg.get("tool_calls"):
        out["tool_calls"] = msg["tool_calls"]
    if msg.get("reasoning_details"):
        out["reasoning_details"] = msg["reasoning_details"]
    return out


def run_task(client, ticker, period_end, close, folder, log_path=None, level=1, sys_prompt=None, user_msg=None, answer_keys=None, ws=None, max_steps=MAX_STEPS, length_notices=0, budget_notice_at=None):
    """user_msg may be a string or a list of content parts (text + image_url) for multimodal tasks."""
    ws = ws or Workspace(folder)
    messages = [{"role": "system", "content": sys_prompt or system_prompt(level)},
                {"role": "user", "content": user_msg or task_message(ticker, period_end, close, level)}]
    traj = {"level": level, "ticker": ticker, "model": getattr(client, "model", "mock"), "started": time.time(), "steps": [],
            "termination": None, "final_text": None, "answer": None, "usage": {"prompt": 0, "completion": 0, "reasoning": 0,
                                                                                 "cached": 0, "cost": 0.0}, "reminders": 0}
    recent = []  # (name, args_json, result) of consecutive calls
    files_read = set()
    t0 = time.time()
    for step in range(1, max_steps + 1):
        try:
            msg, usage, meta = client.chat(messages, ws.schemas())
        except Exception as e:
            traj["termination"], traj["error"] = "api_error", str(e)[:1000]
            break
        u = traj["usage"]
        u["prompt"] += usage.get("prompt_tokens", 0) or 0
        u["completion"] += usage.get("completion_tokens", 0) or 0
        u["reasoning"] += (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0
        u["cached"] += (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0
        u["cost"] += float(usage.get("cost") or 0)
        rec = {"step": step, "meta": meta, "usage": usage, "content": msg.get("content"),
               "reasoning": (msg.get("reasoning") or "")[:4000], "tool_calls": [], "t": round(time.time() - t0, 1)}
        traj["steps"].append(rec)
        messages.append(clean_assistant(msg))
        calls = msg.get("tool_calls") or []
        if not calls and meta.get("finish") == "length" and traj.get("length_notices", 0) < length_notices:
            # output cut off at max_tokens before any tool call: say so (same text for every model), up to length_notices times
            traj["length_notices"] = traj.get("length_notices", 0) + 1
            messages.append({"role": "user", "content": "Your last reply was cut off at the output length limit before any tool call "
                             "was sent. Send smaller pieces of code: build the deck over several run_python calls."})
            continue
        if not calls:
            ans, err = parse_answer(msg.get("content") or "", answer_keys)
            if ans is not None:
                traj["termination"], traj["final_text"], traj["answer"] = "answered", msg.get("content"), ans
                break
            if traj["reminders"] == 0:  # one format reminder, same for every model
                traj["reminders"] = 1
                messages.append({"role": "user", "content": "Please give your final answer now as a single JSON object in a ```json code block with the required keys."})
                continue
            traj["termination"], traj["final_text"] = "gave_up", msg.get("content")
            break
        loop_hit = False
        for tc in calls:
            name = tc.get("function", {}).get("name")
            raw = tc.get("function", {}).get("arguments") or "{}"
            try:
                args = json.loads(raw) if isinstance(raw, str) else raw
                if not isinstance(args, dict):
                    raise ValueError("arguments must be an object")
                result, is_err = ws.call(name, args)
            except (ValueError, json.JSONDecodeError) as e:
                args, result, is_err = raw, f"Error: could not parse arguments: {e}", True
            if name == "read_file" and not is_err and isinstance(args, dict):
                files_read.add(os.path.basename(str(args.get("path"))))
            rec["tool_calls"].append({"name": name, "args": args, "is_error": is_err, "result_chars": len(result),
                                      "result_head": result[:300]})
            messages.append({"role": "tool", "tool_call_id": tc.get("id"), "content": result})
            key = (name, json.dumps(args, sort_keys=True), result)
            if is_err:
                recent = []
            else:
                recent = (recent + [key])[-LOOP_REPEATS:]
                if len(recent) == LOOP_REPEATS and len(set(recent)) == 1:
                    loop_hit = True
        if loop_hit:
            traj["termination"] = "loop"
            break
        if budget_notice_at and step == budget_notice_at:
            # step-budget notice (stopping experiment): one fixed message, sent once
            traj["budget_notice_step"] = step
            messages.append({"role": "user", "content": f"Step budget: you have used {step} of {max_steps} steps. If the deliverable "
                             f"is complete, stop checking and send your final ```json reply now. Otherwise finish the remaining work "
                             f"and reply within the next {max_steps - step} steps."})
    else:
        traj["termination"] = "max_steps"
    traj["n_steps"] = len(traj["steps"])
    traj["seconds"] = round(time.time() - t0, 1)
    traj["files_read"] = sorted(files_read)
    if log_path:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        json.dump({**traj, "messages": messages}, open(log_path, "w"), indent=1, default=str)
    return traj


class MockClient:
    """Scripted 'model' for dry runs: lists files, reads them, runs python, then answers with a given dict."""
    model = "mock"

    def __init__(self, answer, files, wrong_field=None, code="print(1.5*10)"):
        self.answer, self.files, self.i, self.code = dict(answer), files, 0, code
        if wrong_field:
            self.answer[wrong_field] = self.answer[wrong_field] * 1.1

    def chat(self, messages, tools):
        self.i += 1
        usage = {"prompt_tokens": sum(len(str(m.get("content"))) for m in messages) // 4, "completion_tokens": 50, "cost": 0}
        def call(name, args):
            return {"role": "assistant", "content": "", "tool_calls": [{"id": f"c{self.i}", "type": "function",
                    "function": {"name": name, "arguments": json.dumps(args)}}]}, usage, {"provider": "mock"}
        if self.i == 1:
            return call("list_files", {})
        if self.i - 2 < len(self.files):
            return call("read_file", {"path": self.files[self.i - 2]})
        if self.i == len(self.files) + 2:
            return call("run_python", {"code": self.code})
        body = json.dumps({**self.answer, "missing_inputs": [], "notes": "mock"}, indent=1)
        return {"role": "assistant", "content": f"Done.\n```json\n{body}\n```"}, usage, {"provider": "mock"}
