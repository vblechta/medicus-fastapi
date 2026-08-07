FROM python:3.13-bookworm
RUN apt-get update && apt-get install -y \
    firebird-dev \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /api
COPY ./api/requirements.txt /api/requirements.txt
RUN pip install --upgrade pip
RUN pip install -r requirements.txt
# to improve build times
COPY ./api /api
EXPOSE 5000
CMD ["python", "start.py"]
