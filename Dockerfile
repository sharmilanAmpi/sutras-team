# python:3.12-slim, not the host's 3.14: several AI/browser-automation
# packages we're likely to add don't have prebuilt wheels for 3.14 yet
# (confirmed while prototyping — building them needs a Rust toolchain
# this image doesn't have). 3.12 matches ai-server's image in the sutras
# repo too.
FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
COPY src/ ./src/
RUN pip install --no-cache-dir -e ".[dev]"

# --with-deps installs the OS libraries Chromium needs to run headless in
# a minimal container, not just the browser binary itself.
RUN playwright install --with-deps chromium

COPY . .

CMD ["bash"]
