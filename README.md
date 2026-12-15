# Library Management API

A small FastAPI + MySQL project to add books and members, issue and return books, and see fines.

## Run on your machine (no MySQL needed, uses a small SQLite file)

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

Open /docs to try every endpoint in the browser.

## Run with Docker (API + MySQL)

    docker compose up -d --build
    docker compose ps

## Test

    pytest

## Endpoints

| Method | Endpoint | What it does |
|--------|----------|--------------|
| POST | /api/v1/books | Add a book |
| GET | /api/v1/books?search=python | List books with copies available |
| GET | /api/v1/books/{id} | Get one book |
| POST | /api/v1/members | Add a member |
| GET | /api/v1/members | List members |
| POST | /api/v1/loans/issue | Issue a book (14 days, max 3 per member) |
| POST | /api/v1/loans/{id}/return | Return a book (fine is 2 per late day) |
| GET | /api/v1/loans?active=true | List loans, or only books not returned |
| GET | /api/v1/members/{id}/loans | One member's loan history |
| GET | /health | Is the app running |

## Branches

| Branch | Purpose |
|--------|---------|
| main | Base of the project |
| dev | Developers join and check features |
| sandbox | Testing before going live |
| prod | Final live version |

Work is done in feature/<name> branches and merged through pull requests.
Tested on Ubuntu Linux