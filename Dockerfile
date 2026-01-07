# Multi-stage build for Frontend + Backend

# Stage 1: Build Frontend (Node.js)
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend
COPY web/frontend/package.json web/frontend/package-lock.json ./
RUN npm ci
COPY web/frontend/ .
RUN npm run build

# Stage 2: Serve Backend (Python)
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
# Using pip for simplicity in docker, uv is great but simple pip is standard
COPY pyproject.toml .
# We don't have requirements.txt, let's just install based on what we know or use uv
# Let's install uv in docker to sync
RUN pip install uv
COPY uv.lock .
RUN uv sync --frozen

# Copy source code
COPY aelita.jpg .
COPY ascii_morph/ ascii_morph/
COPY web/backend/ web/backend/

# Copy built frontend from previous stage
COPY --from=frontend-builder /app/frontend/dist web/frontend/dist

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

# CRITICAL: Disable NumPy/OpenCV internal threading for multiprocessing performance
# This ensures each Python process uses 1 thread, allowing ProcessPoolExecutor to fully utilize all CPU cores
ENV OMP_NUM_THREADS=1
ENV OPENBLAS_NUM_THREADS=1
ENV MKL_NUM_THREADS=1
ENV VECLIB_MAXIMUM_THREADS=1
ENV NUMEXPR_NUM_THREADS=1
ENV CV_THREAD_COUNT=1
ENV RENDER_WIDTH=640
ENV NUM_PARTICLES=35000
ENV JPEG_QUALITY=80
ENV FRAME_BATCH=20

# Run using uv run to use the venv created by uv sync
CMD ["uv", "run", "python", "web/backend/main.py"]
