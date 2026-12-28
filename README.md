# Payment Failure Agent

An AI agent that works out why payments are failing, then drafts a ticket for a person to approve. A personal prototype on made-up data.

Open `index.html` in a browser. It is one file with no server, login or key.

## How it works
1. `make_cases.py` creates 15 days of invented payments for 10 cases and plants a known fault, or none, on the last day.
2. `run_agent.py` gives Claude four read-only lookups (`tools.py`) and the instructions in `prompt.md`. It never sees the case name or the answer.
3. `score.py` compares each run with the known answer and with a simple rule-based alert.
4. `build_page.py` puts the recorded runs and scores into the page.

## Results: 10 cases, 3 runs each
| | Agent | Simple alert |
|---|---|---|
| Correctly said whether something was wrong | 30 of 30 runs | 8 of 10 cases |
| Named the exact cause | 30 of 30 runs | 3 of 10 cases |
| Sized the loss within 10% | 27 of 30 runs | 3 of 10 cases |

The three misses are the faintest fault. The cases are invented and few, so expect lower scores on real data.

## Run it again
Needs Python 3 and Claude Code. A full run costs about $1.

    python3 make_cases.py
    python3 run_agent.py 3
    python3 score.py
    python3 build_page.py
