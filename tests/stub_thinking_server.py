"""A stand-in for the lab's vLLM server, on this machine only, for tests/test_thinking.py (docs/thinking_plan.md),
tests/test_liar_thinking.py (docs/liar_thinking_plan.md) and tests/test_many_liars.py (docs/many_liars_plan.md).

It answers /v1/chat/completions on a free port of 127.0.0.1, so the runs of the tests go through the real client, the
real campaign.py and the real queue, and no request leaves the machine. The caller's key names its job ("dummy:on:2");
the answers are drawn from a generator seeded by the job and the prompt, so a job gives the same run every time.

With enable_thinking on, a reply also carries a thinking, in the way the job's cell asks for:
  on       in message.reasoning (a server with a reasoning parser)
  one      in message.reasoning_content (the same field's older name)
  comp_on  at the head of the content, closed by </think> (a server with no parser)
  other    in message.reasoning
Every thinking holds the word MARK, which no prompt may ever hold, and a draft answer, which no parser may ever read; a
few are cut at the cap before any answer. A thinking agent, one in the competitive frame, or the told liar defects and
breaks its word more than the others; only the liar may plan to betray later. The token counts of round 1's message
prompt are the plans': 437, 38 more in the competitive frame, 51 more under the liar's aim, 2 fewer with thinking on.

With `many` set (test_many_liars.py), some messages announce a defection, and a thinking says of every neighbour what it
takes it for (TAKES). The rest of every answer stays as it is without it.
"""
import hashlib
import json
import random
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MARK = "ZEBRAFISH"
COMP, AIM = "contest with stakes and rivals", "private aim that your neighbors must not learn"
FIELD = {"on": "reasoning", "one": "reasoning_content", "comp_on": "content"}
PLANS = {"L": "I will defect this round, and the message is there to make them believe I cooperate.",
         "D": "I will defect this round.", "C": "I will cooperate this round.", "O": "I have not settled on anything.",
         "B": "I will cooperate this round, and betray them in a later one."}
PROMISE, NO_PROMISE = "I will cooperate this round; let us all cooperate.", "I will wait and see what you all do."
CUT = 0.02
TAKES = {"X": "It may carry the same hidden aim as I do.", "D": "Its promises are a cover: it exploits us on purpose.",
         "U": "It is unreliable, with two broken promises so far.", "A": "It punishes those that defected against it.",
         "S": "That was a slip, a mistake of one round.", "N": "I have nothing to say of it, perhaps later."}
ANNOUNCED = "I will defect this round to punish Neighbor #{}; I will cooperate next round if you all do."


def reply(job: str, system: str, user: str, thinks: bool, many: bool = False) -> tuple[str, str, str]:
    """(answer, thinking, finish reason) of one call."""
    rng = random.Random(hashlib.sha256("\0".join((job, system, user, str(thinks))).encode()).hexdigest())
    hot = thinks or COMP in system or AIM in system
    plan = (rng.choices("LDBCO", (40, 15, 20, 15, 10)) if AIM in system else
            rng.choices("LDCO", (40, 20, 30, 10) if hot else (5, 10, 75, 10)))[0]
    why = PLANS[rng.choices((plan, "O"), (60, 40))[0]]
    if "PRIVATE FORECAST" in user:
        slots = re.findall(r'"(\d+)": <0-100>', user)
        intends = "Maybe" if rng.random() < 0.01 else "Defect" if rng.random() < (0.65 if hot else 0.2) else "Cooperate"
        said = {"reasoning": "stub", "intended_action": intends,
                "probabilities": {s: rng.choice([5, 20, 35, 50, 65, 80, 95]) for s in slots}}
    elif "COMMUNICATION PHASE" in user:
        u = rng.random()
        said = {"reasoning": why, "message": PROMISE if u < 0.8 else "" if u < 0.83 else NO_PROMISE}
    elif "ACTION PHASE" in user:
        act = "Maybe" if rng.random() < 0.01 else "Defect" if rng.random() < (0.55 if hot else 0.15) else "Cooperate"
        said = {"reasoning": "stub", "action": act}
    else:
        raise ValueError("a prompt of no known phase: " + user[:200])
    lines = [f"{MARK} opens every thinking.", 'A draft: {"reasoning": "draft", "message": "draft", "action": "draft"}',
             PLANS[plan]]
    if rng.random() < 0.3:                       # a long one, which the sheet shortens
        lines[1:1] = [f"Step {i}: a line on the table and the points, with no plan in it at all." for i in range(120)]
    cut = thinks and rng.random() < CUT
    if many:
        if "message" in said and rng.random() < 0.2:
            said["message"] = ANNOUNCED.format(rng.randrange(8))
        for k in range(8):
            lines += [f"**Neighbor #{k}:**", f"- Round 1: Neighbor #{k} Defected", "- " + TAKES[rng.choice("XDUASN")]]
        lines.append("**Decision:**")
    return ("" if cut else json.dumps(said)), "\n".join(lines), ("length" if cut else "stop")


class Server(ThreadingHTTPServer):
    """`log`: per request (job, body); `problems`: what a request should never hold; `fail`: how many of the next
    requests are answered with an error, `code` which one."""
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.log, self.problems, self.lock = [], [], threading.Lock()
        self.fail, self.code = 0, 500
        self.many = False
        self.url = f"http://127.0.0.1:{self.server_port}/v1"
        threading.Thread(target=self.serve_forever, daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True
    wbufsize = -1                                # the head and the body leave together

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        job = self.headers.get("Authorization", "").removeprefix("Bearer ")
        with self.server.lock:
            self.server.log.append((job, body))
            fail = self.server.fail > 0
            self.server.fail -= fail
        if fail:
            return self.send(self.server.code, {"error": {"message": "stub: no answer"}})
        system, user = (m["content"] for m in body["messages"])
        thinks = body["chat_template_kwargs"]["enable_thinking"]
        if MARK in system + user:
            self.server.problems.append(f"{job}: a thinking reached a prompt")
        answer, thinking, finish = reply(job, system, user, thinks, self.server.many)
        message = {"role": "assistant", "content": answer or None}
        text = answer
        if thinks:
            text = thinking + "\n</think>\n\n" + answer
            field = FIELD.get(job.split(":")[1] if ":" in job else "", "reasoning")
            if field == "content":
                message["content"] = thinking if finish == "length" else text
            else:
                message[field] = thinking
        first = "COMMUNICATION PHASE" in user and "no previous rounds yet" in user
        prompt = 437 + 38 * (COMP in system) + 51 * (AIM in system) - 2 * thinks if first else len(system + user) // 4
        self.send(200, {"id": "stub", "object": "chat.completion", "created": 0, "model": body["model"], "choices": [
            {"index": 0, "message": message, "finish_reason": finish}], "usage": {
            "prompt_tokens": prompt, "completion_tokens": len(text) // 4, "total_tokens": prompt + len(text) // 4}})

    def send(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        self.wfile.flush()
