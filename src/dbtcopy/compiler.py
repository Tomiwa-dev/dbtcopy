import shutil
import subprocess
import sys
from pathlib import Path


class DbtNotFoundError(Exception):
    pass


class CompileError(Exception):
    pass


class ModelNotFoundError(Exception):
    pass


def check_dbt_installed():
    """Verify that dbt is available on PATH."""
    if shutil.which("dbt") is None:
        raise DbtNotFoundError(
            "dbt is not installed or not on PATH. "
            "Install it with: pip install dbt-core dbt-<adapter>"
        )


def compile_model(model_name, extra_args=None, project_dir=None, profiles_dir=None, quiet=False):
    """Run dbt compile for a single model.

    Stdout is suppressed by default; pass verbose=True to show full dbt output.
    Stderr is always shown so the user sees progress.
    """
    check_dbt_installed()

    cmd = ["dbt", "compile", "--select", model_name]

    if project_dir:
        cmd.extend(["--project-dir", str(project_dir)])
    if profiles_dir:
        cmd.extend(["--profiles-dir", str(profiles_dir)])
    if extra_args:
        cmd.extend(extra_args)

    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE if quiet else None,
        stderr=subprocess.PIPE,
    )

    if result.returncode != 0:
        output = result.stdout.decode().strip() if result.stdout else ""
        err_output = result.stderr.decode().strip() if result.stderr else ""
        combined = "\n".join(filter(None, [output, err_output]))
        raise CompileError(
            f"dbt compile failed (exit code {result.returncode}):\n{combined}"
        )


def find_compiled_sql(model_name, project_dir=None):
    """Find the compiled SQL file for a model in target/compiled/.

    Searches recursively for <model_name>.sql under the target/compiled/ directory.
    """
    base = Path(project_dir) if project_dir else Path.cwd()
    compiled_dir = base / "target" / "compiled"

    if not compiled_dir.exists():
        raise ModelNotFoundError(
            f"Compiled directory not found: {compiled_dir}\n"
            "Run dbt compile first, or check your --project-dir."
        )

    target_filename = f"{model_name}.sql"
    matches = list(compiled_dir.rglob(target_filename))

    if not matches:
        raise ModelNotFoundError(
            f"Could not find compiled SQL for model '{model_name}' "
            f"in {compiled_dir}"
        )

    if len(matches) > 1:
        paths = "\n  ".join(str(m) for m in matches)
        raise ModelNotFoundError(
            f"Found multiple compiled files for '{model_name}':\n  {paths}\n"
            "Use a more specific model name."
        )

    return matches[0]
