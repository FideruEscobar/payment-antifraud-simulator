# payment-antifraud-simulator

Simulates the full lifecycle of an e-commerce payment transaction and evaluates it against an antifraud process using sample data.

## Transaction flow

1. **Create** – A customer creates a payment transaction on the e-commerce platform.
2. **Pre-validate** – The transaction data is validated before processing (required fields, formats, amounts).
3. **Antifraud evaluation** – The transaction is sent to the antifraud process for analysis.
4. **Scoring** – The antifraud process returns a risk score.
5. **Decision** – Based on the score, the payment process approves or rejects the transaction.
6. **Settlement** – Approved transactions are sent to the bank so the funds are deposited into the merchant's account.

```mermaid
flowchart LR
    A[E-commerce<br/>transaction] --> B[Pre-validation]
    B -->|invalid| R[Rejected]
    B -->|valid| C[Antifraud<br/>evaluation]
    C --> D[Risk score]
    D --> E{Decision}
    E -->|approve| F[Bank<br/>settlement]
    E -->|reject| R
```

## Project structure

```
payment-antifraud-simulator/
├── api/            # API service (Python)
│   ├── __init__.py
│   └── main.py
├── CLAUDE.md       # Rules for working on this project with Claude Code
└── README.md
```

## Architecture

_To be defined._

## Branching

- `main` – stable code.
- `develop` – integration branch; feature branches are created from and merged into `develop`.

## Getting started

_To be defined once the API is implemented._
