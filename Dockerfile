FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
RUN apt-get update && apt-get install -y --no-install-recommends libreoffice-writer fonts-noto-cjk fonts-crosextra-carlito fonts-liberation && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/resume-tailor
COPY pyproject.toml LICENSE README.md ./
COPY resume_tailor ./resume_tailor
COPY examples ./examples
RUN pip install --no-cache-dir .
WORKDIR /work
ENTRYPOINT ["resume-tailor"]
CMD ["--help"]
