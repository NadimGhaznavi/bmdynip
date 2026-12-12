# syntax=docker/dockerfile:1
ARG KUBECTL_IMAGE=registry.k8s.io/kubectl:v1.34.1
FROM ${KUBECTL_IMAGE} AS kubectl
FROM python:3.13-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates cron curl iproute2 mariadb-server mariadb-client util-linux \
    && rm -rf /var/lib/apt/lists/* /var/lib/mysql/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=kubectl /bin/kubectl /usr/local/bin/kubectl
# Named build context containing the operator's verified Linux CLI binary only.
COPY --from=godaddy --chmod=0755 /gddy /opt/prod/godaddy-cli/gddy
COPY bmdynip bmdynip
COPY schema schema
COPY pages/images/bmdynip-logo.png bmdynip/server/static/
COPY deploy/k3s/*.py /app/
COPY --chmod=0755 deploy/k3s/runner /opt/prod/bmdynip/bin/bmdynip
RUN /opt/prod/godaddy-cli/gddy --version && kubectl version --client \
    && ln -s /volume/conf /opt/prod/bmdynip/conf && ln -s /volume/data /opt/prod/bmdynip/data \
    && ln -s /volume/credentials /etc/bmdynip \
    && rm -rf /etc/cron.d && ln -s /volume/cron /etc/cron.d && truncate -s 0 /etc/crontab
ENV PYTHONPATH=/app PYTHONUNBUFFERED=1
CMD ["python", "/app/runtime.py"]
