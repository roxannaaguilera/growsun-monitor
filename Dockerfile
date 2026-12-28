# Start from a small official Python image.
FROM python:3.13-slim

# All following commands run inside /app in the container.
WORKDIR /app

# Copy only the dependency list first.
# Docker caches this layer: if requirements.txt does not change,
# the install below is skipped on rebuilds. Faster builds.
COPY requirements.txt .

# Install dependencies without keeping the pip cache.
RUN pip install --no-cache-dir -r requirements.txt

# Now copy the application code and the dashboard page.
COPY src ./src
COPY static ./static
COPY docs ./docs

# Document that the app listens on port 8000.
EXPOSE 8000

# Start the API when the container runs.
# 0.0.0.0 means: accept connections from outside the container.
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]