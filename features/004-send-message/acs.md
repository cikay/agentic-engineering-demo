---
ac_count: 10
high_priority_count: 9
discovered: 2026-12-29
---

# Acceptance criteria: send a message within the quota

    cost_per_message = 0.2
    daily_quota      = (pool amount + cost_per_message * all messages sent today) / (number of users * 30)
    remaining_quota  = daily_quota - cost_per_message * messages this user sent today

A message is allowed if `remaining_quota` is at least `cost_per_message`. `daily_quota` is the same for all users. `remaining_quota` is for one user.

## AC-1: Send a message

Priority: high
Type: happy path

A registered user with quota sends a message and gets the reply `your message is received`. The message is saved, and the pool goes down by exactly 0.2.

## AC-2: The quota follows the rule

Priority: high
Type: happy path

The number of users means all registered users, donors too. With 60 in the pool and 2 users, `daily_quota` is 1, so each user can send 5 messages. Nothing is rounded: with 100 in the pool and 2 users, `daily_quota` is 1.666..., so each user can send 8 messages, and the rest is not enough for one more.

## AC-3: A user without quota is refused

Priority: high
Type: error

When the `remaining_quota` of a user is smaller than `cost_per_message`, the next message is refused with the error `you hit your limit`. The message is not saved and the pool stays unchanged. When the pool is empty, the first message is refused too.

## AC-4: Messages do not lower the quota

Priority: high
Type: edge case

When one user sends messages, the other users can still send as many messages as before. With 60 in the pool and 2 users, both users can send 5 messages on the same day.

## AC-5: Donations and new users change the quota immediately

Priority: high
Type: happy path

After a donation, a user who hit the limit can send again, if their `remaining_quota` is at least `cost_per_message` again. After a new user registers, `daily_quota` goes down. Example: with 60 in the pool and 2 users, one user sent 4 messages. A third user registers and `daily_quota` becomes 0.666..., enough for 3 messages, so the next message of the first user is refused.

## AC-6: The count starts again each day

Priority: high
Type: edge case

A day starts at 00:00 UTC. Messages from earlier days do not count, and unused messages do not carry over.

## AC-7: An unknown user cannot send

Priority: high
Type: error

A message with a user ID that is not registered, in the wrong format, or missing is refused with the error `this user does not exist`. No message is saved and the pool stays unchanged.

## AC-8: A message text that is not allowed is refused

Priority: high
Type: error

A message text has 1 to 500 characters and is not only spaces. Any other text, or a missing one, is refused with an error that explains the rule. It does not count toward today's messages, and the pool stays unchanged.

## AC-9: Messages at the same time

Priority: high
Type: edge case

When a user has one message left and sends several at the same moment, exactly one is accepted. When several users send at the same moment, the pool goes down by exactly 0.2 for each accepted message.

## AC-10: The count stays after a restart

Priority: medium
Type: data lifecycle

After the app stops and starts again, the messages that a user sent today still count.
