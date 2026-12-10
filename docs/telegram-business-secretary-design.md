# Namour Telegram Business Secretary — Design

## Goal
Turn Namour into a general-purpose AI secretary that a person can connect to their Telegram account through Telegram Business > Chatbots / automatic replies. The assistant should answer ordinary incoming messages on behalf of the connected account, not merely answer questions about Namour.

## Confirmed product behavior
- User selected the general secretary behavior: respond to a broad range of everyday incoming messages.
- This is not a Namour dating-support-only assistant.
- Preserve Namour's existing dating bot features and its existing standalone AI helper.
- Only Telegram Business chats explicitly made accessible by the account owner are eligible.
- Respect Telegram's per-connection can_reply permission and selected chat access.
- Do not send messages if the business connection is disabled, disconnected, or lacks reply permission.
- Keep separate short conversation context per business connection and peer chat.
- The assistant should speak naturally in Persian by default, while matching the language of incoming messages where practical.
- The assistant must not claim to be the account owner when asked; it can answer as the owner's assistant.
- Never send outbound messages to third parties unless they are replies to an incoming eligible business message.
- Avoid exposing other chat histories or stored user profile data to the model.

## Architecture
- Keep the existing aiogram 3 polling architecture initially; Telegram Bot API delivers Business updates through the update stream.
- Handle business_connection updates to persist connection state and permissions.
- Handle business_message updates only.
- Generate a response through the existing OpenAI-compatible AI endpoint and configured model.
- Send replies using Telegram's Business reply mechanism, passing the matching business_connection_id.
- Add persistent SQLite tables for connection state and per-connection/per-chat conversation history.
- Keep normal bot commands and existing handlers unchanged. The Business handler must explicitly ignore unsupported message types and messages that are not eligible for replies.

## Safety and privacy
- Do not use ordinary bot conversations as secretary context.
- Do not process messages from the bot itself or messages without a valid sender/chat.
- Require can_reply and an active connection before answering.
- Bound history length and message size; escape HTML before sending.
- If AI credentials are absent or provider errors, do not send fabricated content; return a short fallback only if it is safe and supported.
- Do not log message bodies, tokens, or private chat contents.
- Business chat access is controlled by the account owner's Telegram UI; only selected accessible chats are processed.

## Rollout
- Work on an isolated feature branch and validate with unit tests and syntax checks.
- Do not change the default branch, deploy, configure a webhook, or alter the live bot token/configuration without separate explicit approval.
- The user must connect the bot through Telegram's Business settings after a tested release is available.

## Acceptance criteria
1. Business connection updates are stored and revocation disables replies.
2. Incoming business messages are ignored unless their connection is active and can_reply is true.
3. Replies use the same business_connection_id and target chat.
4. Context is isolated by connection and chat.
5. Existing normal bot flows remain unaffected.
6. Tests cover permission checks, revocation, history isolation, message filtering, and reply payload construction.
