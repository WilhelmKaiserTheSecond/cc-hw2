# Lab queue (part 2)

## Run tests
    cd part2
    python -m pip install -r requirements-dev.txt
    pytest

## Run with Docker Compose
    cp .env.example .env
    docker compose up -d --build --scale app=3
    docker compose ps
    python tools/concurrent_join.py --url http://localhost:8000 --drain
