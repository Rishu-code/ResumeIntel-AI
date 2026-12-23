"""Rules for the GitHub profile analyzer (Phase 19). Pure functions: no network, no model.

What is measured: README sections, project structure, tests (a test folder, a test command in
CI), deployment files, repository descriptions, and whether the skills named on the resume appear
in the public repositories. Repository count and commit frequency are not measured. They say
nothing reliable about ability, so they are not used anywhere in the report.
"""

from __future__ import annotations

import base64
import re
from typing import Any

from apps.jobs.matching.taxonomy import find_skills, normalise_skill

README_SECTIONS = {
    "installation": re.compile(r"install|setup|getting started", re.IGNORECASE),
    "usage": re.compile(r"usage|how to run|quick ?start|example", re.IGNORECASE),
    "testing": re.compile(r"\btest", re.IGNORECASE),
    "license": re.compile(r"licen[cs]e", re.IGNORECASE),
}
MIN_README_WORDS = 80
SOURCE_DIRS = frozenset({"src", "app", "lib", "internal", "cmd", "pkg"})
TEST_DIRS = frozenset({"tests", "test", "__tests__", "spec"})
DOC_DIRS = frozenset({"docs", "doc"})
LOCK_FILES = frozenset(
    {
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "poetry.lock",
        "uv.lock",
        "Pipfile.lock",
        "go.sum",
        "Cargo.lock",
    }
)
TEST_CONFIG = frozenset(
    {"pytest.ini", "jest.config.js", "jest.config.ts", "vitest.config.ts", "vitest.config.js"}
)
DEPLOY_FILES = frozenset(
    {
        "Dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "vercel.json",
        "netlify.toml",
        "Procfile",
        "render.yaml",
        "fly.toml",
        "app.yaml",
        "serverless.yml",
    }
)
TEST_COMMAND = re.compile(
    r"\b(pytest|npm (run )?test|yarn test|pnpm test|vitest|jest|go test|mvn test|gradle test|"
    r"cargo test|dotnet test|phpunit|rspec|tox)\b",
    re.IGNORECASE,
)
DEPLOY_WORKFLOW = re.compile(
    r"deploy|docker/build-push|vercel|netlify|fly deploy|aws |gcloud|azure/webapp|kubectl|helm",
    re.IGNORECASE,
)
PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def decode_content(payload: dict[str, Any] | None) -> str:
    """Decodes a GitHub contents response. Returns "" when there is no readable text."""
    if not payload or payload.get("encoding") != "base64":
        return ""
    try:
        return base64.b64decode(payload.get("content", "")).decode("utf-8", errors="replace")
    except (ValueError, TypeError):
        return ""


def readme_check(text: str) -> dict[str, Any]:
    words = len(text.split())
    headings = [line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")]
    sections = {
        name: any(pattern.search(heading) for heading in headings)
        for name, pattern in README_SECTIONS.items()
    }
    missing = [name for name, found in sections.items() if not found]
    issues: list[str] = []
    if not text.strip():
        issues.append("No README was found.")
    else:
        if words < MIN_README_WORDS:
            issues.append(f"The README is short ({words} words).")
        for name in missing:
            issues.append(f"No {name} section was found in the headings.")
    return {
        "present": bool(text.strip()),
        "words": words,
        "headings": len(headings),
        "sections": sections,
        "missing_sections": missing,
        "has_code_block": "```" in text,
        "has_image": bool(re.search(r"!\[", text)),
        "issues": issues,
    }


def structure_check(root: set[str], workflows: set[str]) -> dict[str, Any]:
    return {
        "has_source_folder": bool(root & SOURCE_DIRS),
        "has_docs_folder": bool(root & DOC_DIRS),
        "has_license_file": any(name.upper().startswith("LICENSE") for name in root),
        "has_gitignore": ".gitignore" in root,
        "has_lock_file": bool(root & LOCK_FILES),
        "has_ci_workflow": bool(workflows),
        "root_entries": len(root),
    }


def testing_check(root: set[str], workflow_texts: list[str]) -> dict[str, Any]:
    has_folder = bool(root & TEST_DIRS)
    has_config = bool(root & TEST_CONFIG)
    ci_runs_tests = any(TEST_COMMAND.search(text) for text in workflow_texts)
    return {
        "has_test_folder": has_folder,
        "has_test_config": has_config,
        "ci_runs_tests": ci_runs_tests,
    }


def deployment_check(
    root: set[str], workflow_texts: list[str], homepage: str, has_pages: bool
) -> dict[str, Any]:
    deploy_files = sorted(root & DEPLOY_FILES)
    deploy_workflow = any(DEPLOY_WORKFLOW.search(text) for text in workflow_texts)
    return {
        "deploy_files": deploy_files,
        "deploy_workflow": deploy_workflow,
        "has_homepage": bool(homepage.strip()),
        "has_pages_site": has_pages,
        "live_link_checked": False,
    }


def repo_skills(
    repo: dict[str, Any], languages: dict[str, int], readme_text: str
) -> dict[str, list[str]]:
    """Canonical skills visible in one repository, grouped by where they were seen."""
    found: dict[str, list[str]] = {"language": [], "topic": [], "description": [], "readme": []}
    for name in languages:
        skill = normalise_skill(name)
        if skill and skill not in found["language"]:
            found["language"].append(skill)
    for topic in repo.get("topics") or []:
        for skill in find_skills(str(topic).replace("-", " ")):
            if skill not in found["topic"]:
                found["topic"].append(skill)
    for skill in find_skills(repo.get("description") or ""):
        if skill not in found["description"]:
            found["description"].append(skill)
    for skill in find_skills(readme_text):
        if skill not in found["readme"]:
            found["readme"].append(skill)
    return found


def repo_recommendations(
    *,
    repo_name: str,
    description: str,
    readme: dict[str, Any],
    structure: dict[str, Any],
    testing: dict[str, Any],
    deployment: dict[str, Any],
) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []

    def add(priority: str, action: str) -> None:
        items.append({"repo": repo_name, "priority": priority, "action": action})

    if not description.strip():
        add("medium", "Add a one-line description, so a reviewer knows what the project does.")
    if not readme["present"]:
        add("high", "Add a README that says what the project does and how to run it.")
    else:
        for name in readme["missing_sections"]:
            add("medium", f"Add a {name.capitalize()} section to the README.")
        if readme["words"] < MIN_README_WORDS:
            add("medium", "Expand the README with setup steps and one usage example.")
    if not testing["has_test_folder"] and not testing["has_test_config"]:
        add("medium", "Add automated tests for the main behaviour.")
    if (testing["has_test_folder"] or testing["has_test_config"]) and not testing["ci_runs_tests"]:
        add("low", "Run the tests in a CI workflow, so they run on every change.")
    if not structure["has_ci_workflow"]:
        add("low", "Add a CI workflow that installs the project and runs the tests.")
    if not structure["has_license_file"]:
        add("low", "Add a LICENSE file, so others know how they may use the code.")
    if (
        not deployment["has_homepage"]
        and not deployment["deploy_files"]
        and not deployment["has_pages_site"]
    ):
        add(
            "low",
            "If the project runs anywhere, add a demo link, or document the deployment steps.",
        )
    return items


def readme_suggestions(readme: dict[str, Any], repo_name: str) -> list[str]:
    """Template text for missing sections. Placeholders in brackets are for the owner to fill."""
    templates = {
        "installation": "Add an Installation section that lists the exact commands to set up "
        f"{repo_name}, for example: [install command].",
        "usage": "Add a Usage section with one example command and its expected output: "
        "[command] -> [output].",
        "testing": "Add a Testing section that names the test command: [test command].",
        "license": "Add a License section that names the license in the LICENSE file: "
        "[license name].",
    }
    if not readme["present"]:
        return [
            f"Create a README for {repo_name} with a title, a short description and the "
            "sections below."
        ] + [templates[name] for name in templates]
    return [templates[name] for name in readme["missing_sections"] if name in templates]


def consistency(
    resume_text: str, target_skills: list[str], repos: list[dict[str, Any]]
) -> dict[str, Any]:
    """Compares resume skills with the repositories. A skill not seen in repos is not disproved."""
    resume_skills = find_skills(resume_text)
    resume_lines = resume_text.splitlines()
    visible: dict[str, list[dict[str, Any]]] = {}
    repo_only: dict[str, list[dict[str, Any]]] = {}
    for repo in repos:
        for source, skills in repo["skills"].items():
            for skill in skills:
                ref = {"repo": repo["name"], "url": repo["url"], "source": source}
                bucket = visible if skill in resume_skills else repo_only
                bucket.setdefault(skill, [])
                if ref not in bucket[skill]:
                    bucket[skill].append(ref)

    evidence: list[dict[str, Any]] = []
    for skill in resume_skills:
        if skill not in visible:
            continue
        lines = [i + 1 for i, line in enumerate(resume_lines) if skill in find_skills(line)]
        for ref in visible[skill][:3]:
            evidence.append({"skill": skill, "resume_lines": lines, **ref})

    target = set(target_skills)
    return {
        "confirmed": sorted(visible),
        "resume_not_visible": sorted(skill for skill in resume_skills if skill not in visible),
        "repo_not_in_resume": [
            {"skill": skill, "repos": refs} for skill, refs in sorted(repo_only.items())
        ],
        "target_not_visible": sorted(skill for skill in target if skill not in visible),
        "evidence": evidence,
    }


def profile_items(
    repos_found: int, forks: int, consistency_result: dict[str, Any], skipped: int
) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    if repos_found == 0:
        items.append(
            {
                "priority": "high",
                "action": "No public, non-fork repositories were found to analyse. Publish a "
                "project you wrote, with a README, before the next analysis.",
            }
        )
    elif forks * 2 > repos_found + forks:
        items.append(
            {
                "priority": "medium",
                "action": "Most public repositories are forks. Keep the forks you contributed to "
                "and add your own projects, so reviewers see your own work.",
            }
        )
    if consistency_result["resume_not_visible"]:
        names = ", ".join(consistency_result["resume_not_visible"][:5])
        items.append(
            {
                "priority": "medium",
                "action": f"The resume names {names}, which the analysed repositories do not show. "
                "Either link a repository that uses them, or keep them to what you can show.",
            }
        )
    if consistency_result["repo_not_in_resume"]:
        names = ", ".join(item["skill"] for item in consistency_result["repo_not_in_resume"][:5])
        items.append(
            {
                "priority": "low",
                "action": f"The repositories use {names}, which the resume does not name. Add them "
                "where you did the work, if that is accurate.",
            }
        )
    if skipped:
        items.append(
            {
                "priority": "low",
                "action": f"{skipped} repositories were not analysed (limit reached). The analysis "
                "uses the most recently updated ones.",
            }
        )
    return items
