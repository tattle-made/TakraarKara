# Developing Locally

1. Run the database - `docker-compose -f compose.yml up -d`
2. Install dependencies - `uv sync`
3. Activate virtual environment - `source .venv/bin/activate`
4. Run server - `uv run fastapi dev`
Visit http://localhost:8000/docs to see API documentation. 
