---
ac_count: 8
high_priority_count: 7
discovered: 2026-12-26
---

# Acceptance criteria: donate fake money to the pool

## AC-1: Donate to the pool

Priority: high
Type: happy path

A registered user donates an amount. The donor gets a donation ID and the donated amount. The pool grows by exactly that amount. Each donation gets a different ID.

## AC-2: A user can donate many times

Priority: high
Type: happy path

The same user can donate again, also with the same amount. Each donation is saved separately. The pool is the sum of all donations from all users.

## AC-3: An amount that is not allowed is refused

Priority: high
Type: error

An amount is more than 0 and at most 1,000,000, with at most 2 decimal places. So 0.01, 5, 5.5 and 1,000,000 are allowed. Any other amount, a missing one, or one that is not a number is refused with an error that explains the rule. An amount that is not sent as text is refused with the error `an amount must be text`. No donation is saved and the pool stays unchanged.

## AC-4: An unknown user cannot donate

Priority: high
Type: error

A donation with a user ID that is not registered, or without a user ID, is refused with the error `this user does not exist`. No donation is saved and the pool stays unchanged.

## AC-5: Several donations at the same time

Priority: high
Type: edge case

When several users donate at the same moment, all donations are saved and the pool grows by the sum of all of them. No donation is lost.

## AC-6: Donations and the pool stay after a restart

Priority: medium
Type: data lifecycle

After the app stops and starts again, the donations and the pool amount are the same as before.

## AC-7: See the pool amount

Priority: high
Type: happy path

Anyone can see the current pool amount, with 2 decimal places. Before the first donation it is 0.00. After a donation, the new amount is visible immediately.

## AC-8: List the donations

Priority: high
Type: happy path

Anyone can list the donations of all users, newest first. Each donation shows its ID, the username of the donor, the amount and the time it was created, in UTC. The user ID of the donor is not shown, because a user ID is enough to act as that user. The list has at most the 50 newest donations. Before the first donation the list is empty.
