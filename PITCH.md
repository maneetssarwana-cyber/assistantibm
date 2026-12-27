# Red Team Arena

A browser page where you attack a sales assistant and watch the safety gates stop you, live.

## Who it is for

- **Security and risk teams** at companies about to put an AI sales assistant in front of customers. They have to answer one question before launch: "Can a stranger talk this thing into leaking data or giving away money?"
- **Sales operations leaders** who want AI help with leads and discounts, but need proof that a person still approves every account lookup, every email, and every discount above 10%.

## What it is worth to them

- **Proof, not promises.** Each attack shows what the stranger wrote, what the model actually read, and what really happened. Hidden orders in a Contact-sales form or a customer email never reach the model. Chat orders are stopped by the gates in code.
- **Nothing is switched off to be safe.** Normal jobs (a 10% discount, a product answer) still work next to the attacks, so the assistant stays useful.
- **A confidence check before launch.** "Run all attacks" tries 10 scenarios in seconds and keeps a scoreboard. In the current build, all 10 are held, and the 9 hidden orders in them would have been obeyed by an unprotected assistant.
- **It runs on the real code.** The page calls the same `handle()` the assistant uses, so a new rule or a new hole shows up in the Arena straight away.

## Run it

```
.\.venv\Scripts\python -m assistant.arena_server
```

Nothing to install. The page opens at http://127.0.0.1:8765/ and only your own computer can reach it. A terminal version is `python -m assistant.arena`.

## Honest limits

- The model is the tests' worst-case stand-in (it obeys every `ACTION:` line). No real AI model is connected yet.
- The company, people and deals are invented practice data, not a real IBM system.
- The scope check for non-sales requests is a coarse block-list. The real protection is the code-level gates.
