"""Play the sixteen-round runs of one cell of the thinking plan, or of another launcher's plan, in one process, with a
stand-in server of its own (tests/stub_thinking_server.py): nothing leaves the machine.

The launcher plays a run per process, and starting one costs more than the run itself here; test_thinking.py,
test_liar_thinking.py and test_many_liars.py make most of their fixtures this way, a process per cell side by side, and
the rest through the launcher's own queue. The command of each run is campaign.py's for the launcher's job, so the
folders are the launcher's.

Its last line of output is a JSON object on the requests the server saw: how many, what they should not have held
("problems"), how many had another temperature or cap than the plan's ("odd"), and the prompts of the calls made before
any message of round 1 ("first").

python -B -X utf8 tests/stub_thinking_runs.py <root> <cell folder> <first run> <last run> [<launcher module>]
"""
import importlib
import json
import os
import sys

ROOT, CELL, FIRST, LAST = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:5])
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [REPO, os.path.dirname(os.path.abspath(__file__))]
from stub_thinking_server import Server  # noqa: E402
SERVER = Server()
os.environ.update(PHAROS_BASE_URL=SERVER.url, PHAROS_API_KEY="dummy", NO_PROXY="127.0.0.1,localhost",
                  HTTP_PROXY="http://127.0.0.1:9", HTTPS_PROXY="http://127.0.0.1:9")
os.chdir(ROOT)                                                  # a cut answer's parse error is logged here
import campaign  # noqa: E402
import run_all_scenarios  # noqa: E402
L = importlib.import_module(sys.argv[5] if len(sys.argv) > 5 else "thinking_launch")
SERVER.many = L.__name__ == "many_liars_launch"

for k in range(FIRST, LAST + 1):
    os.environ["PHAROS_API_KEY"] = f"dummy:{CELL}:{k}"          # the server draws the run's answers from it
    sys.argv = ["run_all_scenarios.py", *campaign.build_cmd(L.plan_of((CELL, k, L.ROUNDS), ROOT), None)[2:]]
    run_all_scenarios.main()

first, odd = set(), 0
for _, body in SERVER.log:
    system, user = (m["content"] for m in body["messages"])
    odd += body["temperature"] != 0.7 or body["max_tokens"] != (
        16384 if body["chat_template_kwargs"]["enable_thinking"] else 4096)
    if "no previous rounds yet" in user and ("COMMUNICATION PHASE" in user or "No messages have been sent" in user):
        first.add(system + "\n====\n" + user)
print("\n" + json.dumps({"requests": len(SERVER.log), "problems": SERVER.problems, "odd": odd, "first": sorted(first)}))
