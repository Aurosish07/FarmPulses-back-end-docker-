FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

RUN apt-get update && apt-get install -y libpq5

WORKDIR /app

COPY . .

RUN chmod +x /app/entrypoint.sh

RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt
EXPOSE 9000

ENTRYPOINT ["./entrypoint.sh"]