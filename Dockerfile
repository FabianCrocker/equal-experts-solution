FROM python:3.11-slim as base

ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8


FROM base AS python-deps

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl g++ && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip && \
    pip install poetry

WORKDIR /tmp

COPY pyproject.toml poetry.lock ./

RUN poetry config virtualenvs.create false && \
    poetry install --with dev --no-root

RUN mkdir -p /home/dataeng
WORKDIR /home/dataeng

COPY equalexperts_dataeng_exercise /home/dataeng/equalexperts_dataeng_exercise

CMD ["python3", "-m", "equalexperts_dataeng_exercise.scripts.exercise"]
