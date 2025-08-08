# FROM python:3.11

# # Set environment variables
# ENV PYTHONDONTWRITEBYTECODE 1
# ENV PYTHONUNBUFFERED 1

# # Set work directory
# WORKDIR /code

# # Install dependencies
# COPY pyproject.toml poetry.lock /code/

# RUN pip install poetry \
#     && poetry config virtualenvs.create false \
#     && poetry install --no-interaction --no-ansi


# # Copy project
# COPY ./ /code/

# # Expose the application's port
# EXPOSE 4000

# # Run the application
# COPY entrypoint.sh /app_entry/
# RUN chmod +x /app_entry/entrypoint.sh
# ENTRYPOINT ["/app_entry/entrypoint.sh"]

FROM python:3.11

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Set work directory
WORKDIR /code

# Install pip build dependencies before poetry install
RUN pip install --upgrade pip setuptools wheel poetry-core

# Install Poetry
RUN pip install poetry

# Copy dependency files
COPY pyproject.toml poetry.lock /code/

# Disable virtualenv creation and install deps
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi

# Copy project files
COPY ./ /code/

# Expose the application's port
EXPOSE 4000

# Run the application
COPY entrypoint.sh /app_entry/
RUN chmod +x /app_entry/entrypoint.sh
ENTRYPOINT ["/app_entry/entrypoint.sh"]
