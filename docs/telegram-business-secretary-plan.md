# Implementation Plan: Namour Telegram Business Secretary

## Task 1 — Establish safe branch and baseline
- [x] Create feature/telegram-business-secretary from main.
- [ ] Inspect full repository tree and current dependency/CI configuration.
- [ ] Record baseline syntax/test status without modifying live bot configuration.

## Task 2 — Add isolated Business state and conversation storage
- [ ] Add SQLite schema for Business connections and per-chat history.
- [ ] Implement permission/state helpers and bounded history operations.
- [ ] Add unit tests for active/revoked connections, can_reply, and cross-chat isolation.

## Task 3 — Integrate Telegram Business updates
- [ ] Handle business_connection updates and persist current state.
- [ ] Handle business_message updates only.
- [ ] Ignore bot-originated messages, non-text messages initially, inaccessible chats, and unauthorized connections.
- [ ] Reply using the matching business_connection_id.

## Task 4 — General-purpose AI secretary
- [ ] Add a dedicated system prompt for a general secretary, not a dating-only assistant.
- [ ] Reuse existing OpenAI-compatible provider configuration.
- [ ] Keep bounded per-chat context and match the sender's language where practical.
- [ ] Fail closed on missing credentials, revoked permission, or provider errors.

## Task 5 — Verification and review
- [ ] Run Python compile checks and unit tests in an isolated test database.
- [ ] Review handler ordering and ensure existing bot flows are unchanged.
- [ ] Document BotFather/Telegram Business setup steps and limitations.
- [ ] Report exact tests and any unverified behavior.

## Task 6 — Stop before live rollout
- [ ] Do not deploy or alter production token/configuration/webhook without separate explicit approval.
- [ ] Provide the user the steps to connect Namour in Telegram Business after approval.
