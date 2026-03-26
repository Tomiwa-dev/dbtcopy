import sys

import click

from dbtcopy.clipboard import copy_to_clipboard
from dbtcopy.compiler import (
    CompileError,
    DbtNotFoundError,
    ModelNotFoundError,
    compile_model,
    find_compiled_sql,
)


@click.command(
    context_settings={"ignore_unknown_options": True, "allow_extra_args": True},
)
@click.argument("model_name")
@click.option("--print", "-p", "print_sql", is_flag=True, help="Print compiled SQL to stdout instead of copying.")
@click.option("--print-and-copy", is_flag=True, help="Copy to clipboard AND print to stdout.")
@click.option("--no-compile", is_flag=True, help="Skip dbt compile, just find existing compiled SQL.")
@click.option("--project-dir", type=click.Path(), default=None, help="Path to dbt project directory.")
@click.option("--profiles-dir", type=click.Path(), default=None, help="Path to dbt profiles directory.")
@click.option("--quiet", "-q", is_flag=True, help="Hide dbt compile output.")
@click.pass_context
def main(ctx, model_name, print_sql, print_and_copy, no_compile, project_dir, profiles_dir, quiet):
    """Compile a dbt model and copy the clean SQL to your clipboard.

    All extra arguments after MODEL_NAME are passed directly to dbt compile.
    """
    extra_args = ctx.args

    try:
        if not no_compile:
            compile_model(
                model_name,
                extra_args=extra_args,
                project_dir=project_dir,
                profiles_dir=profiles_dir,
                quiet=quiet,
            )

        sql_path = find_compiled_sql(model_name, project_dir=project_dir)
        sql = sql_path.read_text().strip()
        line_count = len(sql.splitlines())
        rel_path = sql_path

        if print_sql:
            print(sql)
        elif print_and_copy:
            copy_to_clipboard(sql)
            print(sql)
            click.echo(f"\u2713 Copied {line_count} lines to clipboard ({rel_path})", err=True)
        else:
            copy_to_clipboard(sql)
            click.echo(f"\u2713 Copied {line_count} lines to clipboard ({rel_path})")

    except DbtNotFoundError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except CompileError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except ModelNotFoundError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
