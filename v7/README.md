# AR v7 native worker — pure v7 core package (r20)

This folder contains the v7 worker's own source files from a production build, exported for review/study.
It does **not** include the AR server wiring, database, frontend, tool implementations, or any binaries.

## Files

- `v7_worker.go` — `V7Worker` itself, the `S` system prompt, responsibility/authority/evidence/data-minimization/independent-verification boundaries, fixed rules, run statistics, wiring to the tool execution base.
- `v7_council.go` — B1–B4 asynchronous four-brain review: private memo, public summary/proposal, independent generation and review, revision/withdrawal, score normalization, stable ordering, feedback inbox, two-phase delivery acknowledgement, durable journal, recovery and cumulative usage.
- `v7_council_test.go` — v7 native behaviour, protocol, failure and safety regression tests.
- `worker-system-prompt.txt` — the `S` static prompt actually rendered in the r20 production build (governance review only; at run time the host also appends trusted constraints, the current intent and untrusted asset content; the trailing preview note never enters a real inference request).

## What the current version does

- `S` is the only executor with a tool loop and write-back ability; B1–B4 have no tools, cannot write to the store, cannot execute and cannot approve.
- The four advisors do independent generation, public cross-review, may only revise/withdraw their own proposals; invalid tools/arguments are ignored; `risk`/`info_gain`/`confidence` are clamped to 0..5; ordering is stable.
- Feedback is delivered only in the last user content of the current `S` request; it is acknowledged only on a successful `Complete` or a `Stream` that reaches `message_stop`/normal end; on failure it is redelivered (at-least-once).
- Private memos, frozen evidence, plans, proposals, feedback state and usage can be replayed and recovered from a JSONL journal (host-file persistence, not a database or cross-machine replication).
- Default advisor output budget is 16384; full evidence is kept by default (no row/character trimming); a value of 0 omits the limit where the code defines it that way.
- Authorization and evidence are kept separate; a successful `report_finding` does not equal independent verification; independent confirmation belongs to the external verifier pipeline — the four-brain ranking is not verification.

## Important: this is not a standalone program

The files start with `package agent`. `V7Worker` needs the host to provide the model provider, the `agentcore` tool loop, AR's tool/hook/guard/state storage and the verifier pipeline. This package is the complete set of v7's own files from the r20 production build, but it cannot be `go build`-ed on its own without the AR host. No AR server files, dependency manifests or build artifacts are included. The `github.com/...` import paths point at host modules that are not part of this package.

## Security boundary

- The r19/r20 prompts explicitly forbid `--noproxy`, clearing/overriding proxy environment variables, self-built relays, and copying tool output or egress-pool secrets into commands, scripts, URLs, reasoning, write-backs or files.
- These are prompts, not enforcement at the execution layer. Host-side enforcement (egress control/network isolation, tool allowlist, redaction, data minimization, legal authorization) is required before any real use; this snapshot is not certified as a production release.
- Public copy note: product identifiers were renamed to `AR` for this export (`AR_V7_*` environment variables). Import paths are unchanged.

## Provenance

Corresponding to production build `v7-native-20261225-r20`; v7 core is unchanged after r19 and r20 is an AR finding-statistics display fix. Source is gofmt-formatted as in that production build. The package contains no credentials, runtime logs, real target evidence or production binaries.
