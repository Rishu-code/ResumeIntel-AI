"""Portfolio project recommendations (Phase 17). Fixed templates, chosen by missing skills.

Each template is written for this product. It names no course, certification or link. Estimated
weeks are planning estimates, not measured times.
"""

from __future__ import annotations

from typing import Any

PROJECT_TEMPLATES: tuple[dict[str, Any], ...] = (
    {
        "id": "job-tracker-api",
        "title": "Job application tracker API",
        "problem_statement": "Track applications, interviews and follow-ups for one user, with an "
        "API that a simple web page could call.",
        "technology_stack": ["Python", "Django", "Django REST framework", "PostgreSQL", "Docker"],
        "required_skills": ["django", "django rest framework", "postgresql", "docker"],
        "features": [
            "Create, edit and delete applications",
            "Record each interview and its outcome",
            "List applications filtered by status",
            "Run the API and database with Docker Compose",
        ],
        "development_milestones": [
            "Model the data and write the first migration",
            "Build the CRUD endpoints with tests",
            "Add filters and pagination",
            "Containerise the service and the database",
        ],
        "expected_learning_outcomes": [
            "Design a relational schema",
            "Write and test a REST API",
            "Run a service in containers",
        ],
        "estimated_weeks": "3 to 4",
    },
    {
        "id": "resume-data-pipeline",
        "title": "Data cleaning pipeline for public job listings",
        "problem_statement": "Turn a messy CSV export of job listings into a clean table that "
        "others can query and check.",
        "technology_stack": ["Python", "pandas", "NumPy", "SQL", "pytest"],
        "required_skills": ["python", "pandas", "sql", "pytest"],
        "features": [
            "Load and validate the raw file",
            "Normalise titles, locations and dates",
            "Write the result to a SQL table",
            "Test each cleaning step",
        ],
        "development_milestones": [
            "Load the raw data and list the problems found",
            "Write the cleaning steps with tests",
            "Load the clean data into SQL",
        ],
        "expected_learning_outcomes": [
            "Clean and check tabular data",
            "Write repeatable data steps",
            "Query results with SQL",
        ],
        "estimated_weeks": "2 to 3",
    },
    {
        "id": "text-classification-service",
        "title": "Text classification service",
        "problem_statement": "Classify short text (for example support tickets) into a few "
        "categories and serve the model behind an API.",
        "technology_stack": ["Python", "scikit-learn", "FastAPI", "Docker"],
        "required_skills": ["python", "scikit-learn", "fastapi", "docker"],
        "features": [
            "Train and save a baseline model",
            "Serve predictions over HTTP",
            "Report accuracy on a held-out set",
            "Run the service in a container",
        ],
        "development_milestones": [
            "Train a baseline and record its accuracy",
            "Expose the prediction endpoint",
            "Containerise and document the service",
        ],
        "expected_learning_outcomes": [
            "Train and evaluate a classical model",
            "Serve a model behind an API",
        ],
        "estimated_weeks": "3 to 4",
    },
    {
        "id": "document-question-answering",
        "title": "Question answering over your own documents",
        "problem_statement": "Answer questions using only the documents a user uploads, and show "
        "which passage each answer came from.",
        "technology_stack": ["Python", "LangChain", "Retrieval augmented generation", "FastAPI"],
        "required_skills": [
            "python",
            "large language models",
            "retrieval augmented generation",
            "langchain",
        ],
        "features": [
            "Split documents into chunks and index them",
            "Retrieve passages for each question",
            "Show the source passage with each answer",
            "Refuse to answer when no passage matches",
        ],
        "development_milestones": [
            "Index a small document set",
            "Retrieve and rank passages",
            "Generate answers that cite their sources",
        ],
        "expected_learning_outcomes": [
            "Build a retrieval step and check it",
            "Ground model answers in sources",
        ],
        "estimated_weeks": "4 to 6",
    },
    {
        "id": "dashboard-frontend",
        "title": "Typed dashboard for an API",
        "problem_statement": "Show the data from an existing API in a typed, tested dashboard with "
        "loading and error states.",
        "technology_stack": ["TypeScript", "React", "Next.js", "REST API"],
        "required_skills": ["typescript", "react", "next.js", "rest api"],
        "features": [
            "Fetch and display a list and a detail page",
            "Show loading and error states",
            "Test the components",
        ],
        "development_milestones": [
            "Set up the typed project and fetch one list",
            "Add the detail page",
            "Add tests and error handling",
        ],
        "expected_learning_outcomes": [
            "Write typed React components",
            "Handle loading and error states",
        ],
        "estimated_weeks": "2 to 3",
    },
    {
        "id": "background-job-service",
        "title": "Background job service",
        "problem_statement": "Run slow tasks (for example sending reports) outside the web "
        "request, with retries and a way to see what failed.",
        "technology_stack": ["Python", "Celery", "Redis", "Docker"],
        "required_skills": ["python", "celery", "redis", "docker"],
        "features": [
            "Queue a task from an API call",
            "Retry a failed task",
            "List failed tasks",
        ],
        "development_milestones": [
            "Run one task through a queue",
            "Add retries and failure records",
            "Run the workers in containers",
        ],
        "expected_learning_outcomes": [
            "Move slow work off the request path",
            "Handle task failures",
        ],
        "estimated_weeks": "2 to 3",
    },
    {
        "id": "cloud-deployment",
        "title": "Deploy a web app with CI/CD",
        "problem_statement": "Deploy a small web app to a cloud account with an automated pipeline "
        "that tests it before each release.",
        "technology_stack": ["Linux", "Docker", "Git", "CI/CD", "AWS"],
        "required_skills": ["linux", "docker", "ci/cd", "aws"],
        "features": [
            "Build a container image from the app",
            "Run tests in a pipeline before deploy",
            "Deploy to a cloud service",
        ],
        "development_milestones": [
            "Containerise the app and run it locally",
            "Add a pipeline that runs the tests",
            "Deploy and document the steps",
        ],
        "expected_learning_outcomes": [
            "Automate tests and deploys",
            "Run an app on a cloud account",
        ],
        "estimated_weeks": "3 to 4",
    },
)


def recommend_projects(
    missing_skills: set[str], have: set[str], limit: int = 3
) -> list[dict[str, Any]]:
    """Templates that cover at least one missing skill, best coverage first.

    Ties go to the template with more skills the user already has, then to the template id.
    """
    scored: list[tuple[int, int, str, dict[str, Any]]] = []
    for template in PROJECT_TEMPLATES:
        required = set(template["required_skills"])
        covered = required & missing_skills
        if not covered:
            continue
        scored.append((-len(covered), -len(required & have), template["id"], template))
    scored.sort(key=lambda item: item[:3])
    result: list[dict[str, Any]] = []
    for covered_count, _, _, template in scored[:limit]:
        required = template["required_skills"]
        result.append(
            {
                **{k: v for k, v in template.items() if k != "required_skills"},
                "required_skills": list(required),
                "covers_missing_skills": sorted(set(required) & missing_skills),
                "already_have_skills": sorted(set(required) & have),
                "match_count": -covered_count,
            }
        )
    return result
