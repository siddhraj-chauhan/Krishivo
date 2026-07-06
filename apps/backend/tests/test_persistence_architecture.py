"""Tests enforcing architectural boundaries and dependency rules for persistence."""

import ast
import os
from pathlib import Path

import pytest


def get_all_python_files(directory: Path) -> list[Path]:
    """Recursively fetch all python files in a directory."""
    files = []
    for root, _, filenames in os.walk(directory):
        for f in filenames:
            if f.endswith(".py"):
                files.append(Path(root) / f)
    return files


def get_imports_from_file(file_path: Path) -> list[str]:
    """Parse a python file and return a list of all absolute import modules."""
    imports = []
    try:
        with open(file_path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(file_path))
    except SyntaxError:
        return []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            # We only care about absolute imports
            imports.append(node.module)
    return imports


def check_directory_imports(
    directory: Path, forbidden_prefixes: list[str]
) -> list[str]:
    """Check all files in a directory for forbidden imports."""
    violations = []
    files = get_all_python_files(directory)
    for f in files:
        imports = get_imports_from_file(f)
        for imp in imports:
            for forbidden in forbidden_prefixes:
                if imp == forbidden or imp.startswith(f"{forbidden}."):
                    violations.append(f"{f.name} imports forbidden module: {imp}")
    return violations


@pytest.fixture(scope="session")
def app_dir() -> Path:
    return Path(__file__).parent.parent / "app"


def test_repositories_do_not_import_fastapi(app_dir: Path) -> None:
    """Repositories should be framework agnostic."""
    repos_dir = app_dir / "infrastructure" / "repositories"
    if not repos_dir.exists():
        pytest.skip("Repositories directory not found.")

    violations = check_directory_imports(repos_dir, ["fastapi"])
    assert not violations, (
        "Found FastAPI imports in repositories:\n" + "\n".join(violations)
    )


def test_shared_layer_does_not_import_infrastructure(app_dir: Path) -> None:
    """The shared kernel/DDD layer must not depend on infrastructure details."""
    shared_dir = app_dir / "shared"
    if not shared_dir.exists():
        pytest.skip("Shared directory not found.")

    violations = check_directory_imports(shared_dir, ["app.infrastructure"])
    assert not violations, (
        "Found Infrastructure imports in Shared layer:\n" + "\n".join(violations)
    )


def test_domain_layer_does_not_import_infrastructure(app_dir: Path) -> None:
    """Domain layer must not depend on infrastructure details."""
    domain_dirs = []

    # Check for a global domain directory
    global_domain = app_dir / "domain"
    if global_domain.exists():
        domain_dirs.append(global_domain)

    # Check for modular monolith domain directories
    modules_dir = app_dir / "modules"
    if modules_dir.exists():
        for module_dir in modules_dir.iterdir():
            if module_dir.is_dir():
                module_domain = module_dir / "domain"
                if module_domain.exists():
                    domain_dirs.append(module_domain)

    if not domain_dirs:
        pytest.skip("No Domain directories found.")

    violations = []
    for d_dir in domain_dirs:
        violations.extend(check_directory_imports(d_dir, ["app.infrastructure"]))

    assert not violations, (
        "Found Infrastructure imports in Domain layer:\n" + "\n".join(violations)
    )


def test_infrastructure_does_not_import_api(app_dir: Path) -> None:
    """Infrastructure must not depend on the API/presentation layer."""
    infra_dir = app_dir / "infrastructure"
    if not infra_dir.exists():
        pytest.skip("Infrastructure directory not found.")

    violations = check_directory_imports(infra_dir, ["app.api"])
    assert not violations, (
        "Found API imports in Infrastructure layer:\n" + "\n".join(violations)
    )

