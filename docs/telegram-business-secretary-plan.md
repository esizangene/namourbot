# Implementation Plan: Namour Telegram Business Secretary

## Task 1 — Establish safe branch and baseline
- [x] Create feature/telegram-business-secretary from main.
- [x] Inspect repository tree, current dependency configuration, and existing aiogram polling architecture.
- [ ] Record baseline syntax/test status without modifying live bot configuration.

## Task 2 — Add isolated Business state and conversation storage
- [x] Add SQLite schema for Business connections and per-chat history.
- [x] Implement permission/state helpers, explicit opt-in, bounded history, update deduplication, and daily usage limits.
- [x] Add unit tests for connection state, can_reply, revocation, opt-in, quotas, deduplication, bounded history, legacy schema upgrade, and cross-chat isolation.

## Task 3 — Integrate Telegram Business updates
- [x] Handle business_connection updates and persist current state.
- [x] Handle business_message updates only.
- [x] Ignore bot/owner-originated messages and require active connection plus can_reply; non-text messages are not handled.
- [x] Reply using the matching business_connection_id.

## Task 4 — General-purpose AI secretary
- [x] Add a dedicated general-purpose secretary prompt, not dating-only.
- [x] Reuse existing OpenAI-compatible provider configuration.
- [x] Keep bounded per-connection/per-chat context and instruct language matching.
- [x] Fail closed on missing credentials, revoked permission, or provider errors.

## Task 5 — Verification and review
- [x] Run Python compile checks and unit tests in an isolated SQLite database through GitHub Actions.
- [x] Review Business handler ordering and keep normal dating-bot handlers unchanged.
- [x] Document BotFather/Telegram Business setup steps and limitations.
- [ ] Report exact tests and any unverified behavior.

## Task 6 — Stop before live rollout
- [ ] Do not deploy or alter production token/configuration/webhook without separate explicit approval.
- [ ] Provide the user the steps to connect Namour in Telegram Business after approval.
