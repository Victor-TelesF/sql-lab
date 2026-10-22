FROM mcr.microsoft.com/devcontainers/base:ubuntu

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        postgresql-client \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /home/vscode/.codex \
    && chown -R vscode:vscode /home/vscode/.codex

# Docker initializes a new codex_data volume with this safe container-specific
# default. Subsequent rebuilds keep the config and state already in the volume.
COPY --chown=vscode:vscode .devcontainer/codex-config.toml /home/vscode/.codex/config.toml
