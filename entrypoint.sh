#!/bin/bash

echo "Waiting for database to be ready..."
python3 manage.py makemigrations
python3 manage.py migrate
python3 manage.py runserver 0.0.0.0:9000
# gunicorn --bind 0.0.0.0:8000 wsgi:application
