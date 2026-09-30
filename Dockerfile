FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY main.py extractor.py resolver.py ./

ENTRYPOINT ["python", "main.py"]
