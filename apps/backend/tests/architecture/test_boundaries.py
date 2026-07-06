"""Tests enforcing architectural boundaries and dependency rules."""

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
    return Path(__file__).parent.parent.parent / "app"


def test_domain_layer_does_not_import_frameworks(app_dir: Path) -> None:
    """Domain layer must not depend on fastapi, sqlalchemy, or infrastructure."""
    domain_dirs = []

    global_domain = app_dir / "domain"
    if global_domain.exists():
        domain_dirs.append(global_domain)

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
    forbidden = ["app.infrastructure", "fastapi", "sqlalchemy"]
    for d_dir in domain_dirs:
        violations.extend(check_directory_imports(d_dir, forbidden))

    assert not violations, (
        "Found forbidden imports in Domain layer:\n" + "\n".join(violations)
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


def test_application_layer_does_not_import_sqlalchemy(app_dir: Path) -> None:
    """Application layer must not depend on sqlalchemy details."""
    app_dirs = []

    modules_dir = app_dir / "modules"
    if modules_dir.exists():
        for module_dir in modules_dir.iterdir():
            if module_dir.is_dir():
                app_layer = module_dir / "application"
                if app_layer.exists():
                    app_dirs.append(app_layer)

    if not app_dirs:
        pytest.skip("No Application directories found.")

    violations = []
    forbidden = ["sqlalchemy"]
    for d_dir in app_dirs:
        violations.extend(check_directory_imports(d_dir, forbidden))

    assert not violations, (
        "Found forbidden imports in Application layer:\n" + "\n".join(violations)
    )

def test_api_layer_does_not_import_orm(app_dir: Path) -> None:
    """API layer must not depend on sqlalchemy or DB models directly."""
    api_dirs = []

    modules_dir = app_dir / "modules"
    if modules_dir.exists():
        for module_dir in modules_dir.iterdir():
            if module_dir.is_dir():
                api_layer = module_dir / "api"
                if api_layer.exists():
                    api_dirs.append(api_layer)

    if not api_dirs:
        pytest.skip("No API directories found.")

    violations = []
    forbidden = ["sqlalchemy"]
    for d_dir in api_dirs:
        violations.extend(check_directory_imports(d_dir, forbidden))
        # Custom rule for DB models
        for f in get_all_python_files(d_dir):
            imports = get_imports_from_file(f)
            for imp in imports:
                if "infrastructure.database.models" in imp:
                     violations.append(f"{f.name} imports forbidden DB models: {imp}")

    assert not violations, (
        "Found forbidden imports in API layer:\n" + "\n".join(violations)
    )


def test_modules_cannot_cross_import_infrastructure(app_dir: Path) -> None:
    """Modules must not directly import another module's infrastructure."""
    modules_dir = app_dir / "modules"
    if not modules_dir.exists():
        pytest.skip("Modules directory not found.")

    violations = []
    for source_module in modules_dir.iterdir():
        if not source_module.is_dir():
            continue

        source_name = source_module.name

        for target_module in modules_dir.iterdir():
            if not target_module.is_dir() or target_module.name == source_name:
                continue

            forbidden_target = f"app.modules.{target_module.name}.infrastructure"
            violations.extend(
                check_directory_imports(source_module, [forbidden_target])
            )

    assert not violations, (
        "Found cross-module infrastructure imports:\n" + "\n".join(violations)
    )
