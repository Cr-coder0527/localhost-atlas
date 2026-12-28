# Localhost Atlas in a container.
#
# To see the host's ports (not just the container's), run with host
# networking and, for process names, host PID namespace:
#   docker build -t localhost-atlas .
#   docker run --rm --network host --pid host localhost-atlas
FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY atlas ./atlas
RUN pip install --no-cache-dir . \
    && useradd --create-home atlas
USER atlas

ENTRYPOINT ["atlas"]
CMD ["--help"]
