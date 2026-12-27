FROM docker.io/library/python:3.13-slim-trixie@sha256:493c6c74ffc9a9c235ac232846b1fef2820e08dcdf3ac3218b31a9ca074ff66d
WORKDIR /opt/prod/bmdynip
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl iproute2 tzdata python3-gssapi \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL --max-time 90 https://github.com/godaddy/cli/releases/download/v0.3.0/gddy-x86_64-unknown-linux-gnu.tar.gz -o /tmp/gddy.tar.gz \
    && echo '932949b62b6b4715ef4b5452988099909c392ad37fe1a46beed7de11f486a274  /tmp/gddy.tar.gz' | sha256sum -c - \
    && mkdir -p /opt/prod/godaddy-cli && tar -xzf /tmp/gddy.tar.gz -C /opt/prod/godaddy-cli gddy \
    && chmod 0755 /opt/prod/godaddy-cli/gddy && rm /tmp/gddy.tar.gz
COPY deploy/container/requirements.txt .
RUN python -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r requirements.txt && python -m pip check
COPY bmdynip/ ./bmdynip/
COPY pages/images/bmdynip-logo.png ./bmdynip/server/static/
COPY conf/bmdynip.json ./conf/bmdynip.json
COPY deploy/container/runner ./bin/bmdynip
RUN chmod -R go+rX bmdynip conf bin && chmod 0755 bin/bmdynip
ENV PYTHONPATH=/usr/lib/python3/dist-packages
RUN python -c "import gssapi"
ENV BMDYNIP_CONTAINER=1 HOME=/tmp TZ=America/Toronto PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 65532:65532
EXPOSE 49700
ENTRYPOINT ["python", "-m", "bmdynip.server", "--drain-on-term"]
