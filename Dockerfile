FROM python:3.13-slim
LABEL maintainer="IcePack"

ENV PYTHONUNBUFFERED=1

COPY ./requirements.txt /tmp/requirements.txt
COPY ./pyproject.toml /ShahrGpt/pyproject.toml
COPY ./Web /ShahrGpt/Web
COPY ./ai /ShahrGpt/ai

WORKDIR /ShahrGpt
EXPOSE 7070

ARG PIP_INDEX_URL=https://pypi.org/simple
# ARG PIP_INDEX_URL=https://mirror-pypi.runflare.com/simple

RUN python -m pip install --upgrade pip && \
    pip install -i ${PIP_INDEX_URL} -r /tmp/requirements.txt && \
    pip install -i ${PIP_INDEX_URL} -e /ShahrGpt && \
    rm -rf /tmp
    # adduser \
    #     --disabled-password \
    #     --no-create-home \
    #     django-user

ENV PATH="/ViPy/bin:$PATH"

# USER django-user
