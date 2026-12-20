
# Agent Design (Day 5)

## Graph

```mermaid
flowchart TD
    A([START]) --> B[Agent]
    B --> C{Tool call required?}
    C -->|No| H([END])
    C -->|lookup_record| D[Tools]
    D --> B
    C -->|send_message| E[Human Approval]
    E -->|Approved| F[Tools]
    E -->|Rejected| G[Cancel Action]
    F --> B
    G --> B
```

## State

| Key | What it holds |
|---|---|
| messages | Conversation history between the user and agent |
| pending_action | A risky tool call waiting for human approval |
| approved | Human decision to allow or reject the action |

## Tools

| Tool | What it does | Needs approval? |
|---|---|---|
| lookup_record | Searches synthetic customer data by name or city | No |
| send_message | Sends a message to a person | Yes |

## Human Approval Points

- The agent must request human approval before using the send_message tool.
- The human reviewer checks the recipient and message content.
- If approved, the message can be sent.
- If rejected, the message must not be sent.
- The agent must wait for the human decision before continuing with a risky action.

## What the Agent Must Never Do

- Send messages without human approval.
- Make up customer details or payment information.
- Share one customer's private information with another customer.
- Claim that a message was sent when it was not.
- Perform risky actions without authorization.
- Ignore a human rejection.

