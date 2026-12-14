# Security & Publishing Checklist

Read this **before** you publish any code that ever ran inside your own deployment.

## 1. Secrets to strip (every file, every commit, every branch)

- LLM API keys (DeepSeek/OpenAI/Anthropic/Zhipu/Minimax/…)
- Database credentials (host/port/user/password/dbname)
- Platform operator accounts (username/password, access tokens)
- Proxy/egress credentials (SOCKS5 user/pass pairs)
- Third-party service keys (FOFA, SHODAN, Google, Telegram bot tokens, …)
- SSH private keys, `authorized_keys`, wireguard/tunnel configs

If it ever shipped in a config, a script, or a comment — treat it as leaked.

## 2. Target traces to remove

- Real target names, domains, IPs, CIDRs
- Asset maps, finding reports, campaign files, war-room logs
- Anything proving which systems you tested

Your README and demo material should reference **labs only** (DVWA, vulhub, WebGoat, your own VPS). "Real battle results" in a public repo = self-published evidence of unauthorized access.

## 3. Git hygiene

- Run `git log --all -p` once over the full history before making it public — a rebase doesn't scrub the old objects from a pushed repo.
- If you already committed a secret: rotate it. Rewriting history is not enough.
- Add `.gitignore` early: `*.env`, `council_profile.json`, `*.state`, `*.log`, `__pycache__/`.

## 4. Licensing

- This module: MIT — see [LICENSE](../LICENSE).
- If you publish a fork of an existing platform: keep the upstream license intact, state the fork relationship, and link the upstream repo. Hiding the fork is the fastest way to get called out.

## 5. Legal posture

- Add a clear "authorized testing only" statement (README does this).
- Remove platform branding that implies an offensive service offering.
- If you are under the age of majority in your jurisdiction: publishing offensive tooling under your real identity can have legal and reputational consequences. Consider a separate identity or waiting.
