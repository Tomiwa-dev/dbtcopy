import os
import subprocess
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from click.testing import CliRunner

from dbtcopy.compiler import (
    CompileError,
    DbtNotFoundError,
    ModelNotFoundError,
    check_dbt_installed,
    compile_model,
    find_compiled_sql,
)
from dbtcopy.cli import main


class TestCheckDbtInstalled:
    def test_raises_when_dbt_not_found(self):
        with patch("dbtcopy.compiler.shutil.which", return_value=None):
            with pytest.raises(DbtNotFoundError):
                check_dbt_installed()

    def test_passes_when_dbt_found(self):
        with patch("dbtcopy.compiler.shutil.which", return_value="/usr/local/bin/dbt"):
            check_dbt_installed()


class TestCompileModel:
    def test_runs_dbt_compile(self):
        with patch("dbtcopy.compiler.shutil.which", return_value="/usr/local/bin/dbt"):
            with patch("dbtcopy.compiler.subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                compile_model("my_model")
                args = mock_run.call_args[0][0]
                assert args[:4] == ["dbt", "compile", "--select", "my_model"]

    def test_passes_extra_args(self):
        with patch("dbtcopy.compiler.shutil.which", return_value="/usr/local/bin/dbt"):
            with patch("dbtcopy.compiler.subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                compile_model("my_model", extra_args=["--target=prod", "--full-refresh"])
                args = mock_run.call_args[0][0]
                assert "--target=prod" in args
                assert "--full-refresh" in args

    def test_passes_project_dir(self):
        with patch("dbtcopy.compiler.shutil.which", return_value="/usr/local/bin/dbt"):
            with patch("dbtcopy.compiler.subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                compile_model("my_model", project_dir="/some/path")
                args = mock_run.call_args[0][0]
                assert "--project-dir" in args
                assert "/some/path" in args

    def test_default_shows_stdout(self):
        with patch("dbtcopy.compiler.shutil.which", return_value="/usr/local/bin/dbt"):
            with patch("dbtcopy.compiler.subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                compile_model("my_model")
                assert mock_run.call_args[1]["stdout"] is None

    def test_quiet_suppresses_stdout(self):
        with patch("dbtcopy.compiler.shutil.which", return_value="/usr/local/bin/dbt"):
            with patch("dbtcopy.compiler.subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                compile_model("my_model", quiet=True)
                assert mock_run.call_args[1]["stdout"] == subprocess.PIPE

    def test_raises_on_compile_failure(self):
        with patch("dbtcopy.compiler.shutil.which", return_value="/usr/local/bin/dbt"):
            with patch("dbtcopy.compiler.subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(
                    returncode=1,
                    stdout=b"Compilation Error: something went wrong",
                    stderr=b"",
                )
                with pytest.raises(CompileError, match="something went wrong"):
                    compile_model("my_model")


class TestFindCompiledSql:
    def test_finds_sql_file(self, tmp_path):
        compiled_dir = tmp_path / "target" / "compiled" / "project" / "models"
        compiled_dir.mkdir(parents=True)
        sql_file = compiled_dir / "my_model.sql"
        sql_file.write_text("SELECT 1")

        result = find_compiled_sql("my_model", project_dir=str(tmp_path))
        assert result == sql_file

    def test_finds_nested_sql_file(self, tmp_path):
        compiled_dir = tmp_path / "target" / "compiled" / "project" / "models" / "staging"
        compiled_dir.mkdir(parents=True)
        sql_file = compiled_dir / "my_model.sql"
        sql_file.write_text("SELECT 1")

        result = find_compiled_sql("my_model", project_dir=str(tmp_path))
        assert result == sql_file

    def test_raises_when_compiled_dir_missing(self, tmp_path):
        with pytest.raises(ModelNotFoundError, match="Compiled directory not found"):
            find_compiled_sql("my_model", project_dir=str(tmp_path))

    def test_raises_when_model_not_found(self, tmp_path):
        compiled_dir = tmp_path / "target" / "compiled"
        compiled_dir.mkdir(parents=True)

        with pytest.raises(ModelNotFoundError, match="Could not find"):
            find_compiled_sql("my_model", project_dir=str(tmp_path))

    def test_raises_on_multiple_matches(self, tmp_path):
        for subdir in ["models", "snapshots"]:
            d = tmp_path / "target" / "compiled" / "project" / subdir
            d.mkdir(parents=True)
            (d / "my_model.sql").write_text("SELECT 1")

        with pytest.raises(ModelNotFoundError, match="multiple"):
            find_compiled_sql("my_model", project_dir=str(tmp_path))


class TestCli:
    def test_help(self):
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "MODEL_NAME" in result.output

    def test_no_compile_and_print(self, tmp_path):
        compiled_dir = tmp_path / "target" / "compiled" / "project" / "models"
        compiled_dir.mkdir(parents=True)
        sql_file = compiled_dir / "my_model.sql"
        sql_file.write_text("SELECT 1\nFROM table")

        runner = CliRunner()
        result = runner.invoke(
            main,
            ["my_model", "--no-compile", "--print", f"--project-dir={tmp_path}"],
        )
        assert result.exit_code == 0
        assert "SELECT 1" in result.output

    def test_no_compile_copies_to_clipboard(self, tmp_path):
        compiled_dir = tmp_path / "target" / "compiled" / "project" / "models"
        compiled_dir.mkdir(parents=True)
        sql_file = compiled_dir / "my_model.sql"
        sql_file.write_text("SELECT 1\nFROM table")

        runner = CliRunner()
        with patch("dbtcopy.cli.copy_to_clipboard", return_value=True) as mock_copy:
            result = runner.invoke(
                main,
                ["my_model", "--no-compile", f"--project-dir={tmp_path}"],
            )
            assert result.exit_code == 0
            mock_copy.assert_called_once()
            assert "Copied 2 lines" in result.output

    def test_error_when_model_not_found(self, tmp_path):
        compiled_dir = tmp_path / "target" / "compiled"
        compiled_dir.mkdir(parents=True)

        runner = CliRunner()
        result = runner.invoke(
            main,
            ["nonexistent", "--no-compile", f"--project-dir={tmp_path}"],
        )
        assert result.exit_code == 1
        assert "Could not find" in result.output
