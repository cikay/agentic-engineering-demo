# Acceptance specs: send a message within the quota

Each scenario has a tag that links it to a criterion in `acs.md`.

Feature: Send a message within the quota

@AC-1
Scenario: Send a message
  Given "ayse" is registered
  And "ayse" donated 60
  When "ayse" sends the message "hello"
  Then the user gets the reply "your message is received"
  And the message "hello" from "ayse" is saved
  And the pool amount is 59.80

@AC-2
Scenario Outline: The quota comes from the pool and the number of users
  Given <users> users are registered
  And "user_1" donated <donation>
  When "user_1" sends messages until one is refused
  Then <accepted> messages are accepted
  And the last message is refused with "you hit your limit"
  And the pool amount is <pool>

  Examples:
    | users | donation | accepted | pool    |
    | 10    | 3000     | 50       | 2990.00 |
    | 2     | 60       | 5        | 59.00   |
    | 2     | 100      | 8        | 98.40   |
    | 1     | 6        | 1        | 5.80    |
    | 1     | 5.99     | 0        | 5.99    |

@AC-3
Scenario: A user who hit the limit is refused
  Given "ayse" is registered
  And "ayse" donated 6
  And "ayse" sent 1 message
  When "ayse" sends the message "one more"
  Then the message is refused with "you hit your limit"
  And 1 message is saved
  And the pool amount is 5.80

@AC-3
Scenario: Nobody can send when the pool is empty
  Given "ayse" is registered
  When "ayse" sends the message "hello"
  Then the message is refused with "you hit your limit"
  And 0 messages are saved
  And the pool amount is 0.00

@AC-4
Scenario: Messages from one user do not lower the quota of another user
  Given 2 users are registered
  And "user_1" donated 60
  And "user_1" sent 5 messages
  When "user_2" sends messages until one is refused
  Then 5 messages are accepted
  And the last message is refused with "you hit your limit"
  And the pool amount is 58.00

@AC-5
Scenario: After a donation, a user who hit the limit can send again
  Given "ayse" is registered
  And "ayse" donated 6
  And "ayse" sent 1 message
  When "ayse" donates 6
  And "ayse" sends the message "hello again"
  Then the user gets the reply "your message is received"
  And the pool amount is 11.60

@AC-5
Scenario: A donation that is too small does not give a new message
  Given "ayse" is registered
  And "ayse" donated 6
  And "ayse" sent 1 message
  When "ayse" donates 5.99
  And "ayse" sends the message "hello again"
  Then the message is refused with "you hit your limit"
  And the pool amount is 11.79

@AC-5
Scenario: A new user can lower the quota below the messages already sent
  Given "ayse" is registered
  And "baran" is registered
  And "ayse" donated 60
  And "ayse" sent 4 messages
  When a new user registers as "cem"
  And "ayse" sends the message "hello"
  Then the message is refused with "you hit your limit"
  And 4 messages are saved
  And the pool amount is 59.20

@AC-6
Scenario Outline: Messages from yesterday do not count today
  Given "ayse" is registered
  And "ayse" donated 60
  And "ayse" sent <yesterday> yesterday at 23:59 UTC
  When "ayse" sends messages until one is refused
  Then 9 messages are accepted
  And the last message is refused with "you hit your limit"
  And the pool amount is <pool>

  Examples:
    | yesterday   | pool  |
    | 1 message   | 58.00 |
    | 10 messages | 56.20 |

@AC-6
Scenario: A message from the first moment of the day counts today
  Given "ayse" is registered
  And "ayse" donated 6
  And "ayse" sent 1 message today at 00:00 UTC
  When "ayse" sends the message "hello"
  Then the message is refused with "you hit your limit"
  And the pool amount is 5.80

@AC-7
Scenario: An unknown user cannot send a message
  Given "ayse" is registered
  And "ayse" donated 60
  When someone sends a message with a user ID that is not registered
  Then the message is refused with "this user does not exist"
  And 0 messages are saved
  And the pool amount is 60.00

@AC-7
Scenario: A message with a user ID in the wrong format is refused
  Given "ayse" is registered
  And "ayse" donated 60
  When someone sends a message with the user ID "abc"
  Then the message is refused with "this user does not exist"
  And 0 messages are saved
  And the pool amount is 60.00

@AC-7
Scenario: A message without a user ID is refused
  Given "ayse" is registered
  And "ayse" donated 60
  When someone sends a message without a user ID
  Then the message is refused with "this user does not exist"
  And 0 messages are saved
  And the pool amount is 60.00

@AC-8
Scenario Outline: A message text with an allowed length
  Given "ayse" is registered
  And "ayse" donated 60
  When "ayse" sends a message with <length> characters
  Then the user gets the reply "your message is received"
  And 1 message is saved
  And the pool amount is 59.80

  Examples:
    | length |
    | 1      |
    | 500    |

@AC-8
Scenario Outline: A message text that is not allowed is refused
  Given "ayse" is registered
  And "ayse" donated 60
  When "ayse" sends a message with <text>
  Then the message is refused with "a message has 1 to 500 characters and is not only spaces"
  And 0 messages are saved
  And the pool amount is 60.00

  Examples:
    | text           |
    | 0 characters   |
    | 501 characters |
    | only spaces    |
    | no text        |

@AC-8
Scenario: A message that is not sent as text is refused
  Given "ayse" is registered
  And "ayse" donated 60
  When "ayse" sends the number 5 as a message, not as text
  Then the message is refused with "a message must be text"
  And 0 messages are saved
  And the pool amount is 60.00

@AC-9
Scenario: One user sends several messages at the same time with one message left
  Given "ayse" is registered
  And "ayse" donated 6
  When "ayse" sends 5 messages at the same time
  Then 1 message is accepted
  And the other 4 messages are refused with "you hit your limit"
  And 1 message is saved
  And the pool amount is 5.80

@AC-9
Scenario: Several users send at the same time
  Given 10 users are registered
  And "user_1" donated 300
  When the 10 users send one message each at the same time
  Then 10 messages are accepted
  And 10 messages are saved
  And the pool amount is 298.00
