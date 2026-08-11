"""OneKey CLI - Agent interface for e-commerce automation."""

import json
import sys
from pathlib import Path
from typing import Optional

try:
    import typer
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.progress import Progress
except ImportError:
    print("Please install dependencies: pip install typer rich httpx")
    sys.exit(1)

from .client import OneKeyClient

app = typer.Typer(
    name="onekey",
    help="OneKey e-commerce automation CLI",
    no_args_is_help=True,
)
console = Console()


def _client() -> OneKeyClient:
    return OneKeyClient()


def _print_json(data):
    console.print_json(json.dumps(data, ensure_ascii=False))


# ── Task commands ──

@app.command()
def list(
    status: Optional[str] = typer.Option(None, "--status", "-s", help="Filter by status"),
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """List all tasks."""
    c = _client()
    tasks = c.list_tasks(status)
    if json_out:
        _print_json(tasks)
        return
    if not tasks:
        console.print("[dim]No tasks found.[/dim]")
        return
    table = Table(show_header=True, header_style="bold")
    table.add_column("ID", style="cyan", width=12)
    table.add_column("Name", width=20)
    table.add_column("Status", width=12)
    table.add_column("Progress", width=8)
    table.add_column("Ratio", width=6)
    table.add_column("Created", width=20)
    for t in tasks:
        table.add_row(
            t["id"],
            t.get("product_name", "")[:20] or "-",
            t["status"],
            f"{t.get('progress_pct', 0)}%",
            t.get("ratio", ""),
            (t.get("created_at") or "")[:19],
        )
    console.print(table)


@app.command()
def create(
    name: str = typer.Option("", "--name", "-n", help="Product name"),
    selling_points: str = typer.Option(..., "--selling-points", "-s", help="Core selling points"),
    category: str = typer.Option("", "--category", "-c", help="Product category"),
    audience: str = typer.Option("", "--audience", "-a", help="Target audience"),
    platforms: str = typer.Option("xiaohongshu,douyin,taobao", "--platforms", "-p", help="Target platforms"),
    ratio: str = typer.Option("9:16", "--ratio", "-r", help="Aspect ratio (9:16 or 16:9)"),
    image: Optional[str] = typer.Option(None, "--image", "-i", help="Path to product image"),
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Create a new task and optionally upload an image."""
    c = _client()
    task = c.create_task(
        product_name=name,
        selling_points=selling_points,
        category=category,
        audience=audience,
        platforms=platforms,
        ratio=ratio,
    )
    if image:
        c.upload_image(task["id"], image)
        task = c.get_task(task["id"])
    if json_out:
        _print_json(task)
        return
    console.print(f"[green]Created task[/green] {task['id']}")
    if image:
        console.print(f"[green]Uploaded image:[/green] {image}")


@app.command()
def batch(
    file: str = typer.Option(..., "--file", "-f", help="JSON file with array of task specs"),
):
    """Batch create tasks from a JSON file."""
    c = _client()
    tasks = json.loads(Path(file).read_text())
    results = c.batch_create(tasks)
    console.print(f"[green]Created {len(results)} tasks[/green]")
    for t in results:
        console.print(f"  {t['id']} - {t.get('product_name', '-')}")


@app.command()
def show(
    task_id: str = typer.Argument(..., help="Task ID"),
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Show task details."""
    c = _client()
    task = c.get_task(task_id)
    if json_out:
        _print_json(task)
        return
    console.print(Panel.fit(
        f"[cyan]ID:[/cyan] {task['id']}\n"
        f"[cyan]Status:[/cyan] {task['status']}\n"
        f"[cyan]Product:[/cyan] {task.get('product_name', '-')}\n"
        f"[cyan]Selling points:[/cyan] {task.get('selling_points', '-')}\n"
        f"[cyan]Ratio:[/cyan] {task.get('ratio', '-')}\n"
        f"[cyan]Progress:[/cyan] {task.get('progress_pct', 0)}%\n"
        f"[cyan]Stage:[/cyan] {task.get('current_stage_detail', '-')}",
        title=f"Task {task_id}",
    ))
    if task.get("assets"):
        console.print("\n[bold]Assets:[/bold]")
        for a in task["assets"]:
            console.print(f"  [{a['asset_type']}] {a['label']} (id={a['id']})")
    if task.get("error"):
        console.print(f"\n[red]Error:[/red] {task['error']}")


@app.command()
def enqueue(
    task_id: Optional[str] = typer.Argument(None, help="Task ID (omit for --all)"),
    all_tasks: bool = typer.Option(False, "--all", help="Enqueue all draft tasks"),
):
    """Enqueue a task (or all drafts) for processing."""
    c = _client()
    if all_tasks:
        results = c.enqueue_all()
        console.print(f"[green]Enqueued {len(results)} tasks[/green]")
    elif task_id:
        task = c.enqueue(task_id)
        console.print(f"[green]Enqueued task[/green] {task_id}")
    else:
        console.print("[red]Provide a task ID or use --all[/red]")
        raise typer.Exit(1)


@app.command()
def wait(
    task_id: str = typer.Argument(..., help="Task ID to wait for"),
    timeout: int = typer.Option(600, "--timeout", "-t", help="Max seconds to wait"),
):
    """Wait for a task to complete. Polls until ready or failed."""
    import time
    c = _client()
    start = time.time()
    with Progress() as prog:
        task_id_p = prog.add_task("Processing...", total=100)
        while True:
            task = c.get_task(task_id)
            pct = task.get("progress_pct", 0)
            prog.update(task_id_p, completed=pct, description=task.get("current_stage_detail") or task["status"])
            if task["status"] == "ready":
                prog.update(task_id_p, completed=100)
                console.print(f"\n[green]Task ready![/green]")
                _print_json(task)
                return
            if task["status"] == "failed":
                console.print(f"\n[red]Task failed![/red] {task.get('error', '')}")
                raise typer.Exit(1)
            if time.time() - start > timeout:
                console.print(f"\n[yellow]Timeout after {timeout}s[/yellow]")
                raise typer.Exit(1)
            time.sleep(3)


@app.command()
def download(
    task_id: str = typer.Argument(..., help="Task ID"),
    asset_id: int = typer.Argument(..., help="Asset ID"),
    out: str = typer.Option(".", "--out", "-o", help="Output directory or file"),
):
    """Download a task asset (video, image, keyframe)."""
    c = _client()
    task = c.get_task(task_id)
    asset = next((a for a in task["assets"] if a["id"] == asset_id), None)
    if not asset:
        console.print(f"[red]Asset {asset_id} not found[/red]")
        raise typer.Exit(1)
    out_path = out if Path(out).suffix else str(Path(out) / f"{asset['asset_type']}-{asset['label']}.{'mp4' if 'video' in asset['asset_type'] else 'png'}")
    result = c.download_asset(task_id, asset_id, out_path)
    if result.startswith("http"):
        console.print(f"[cyan]Remote URL:[/cyan] {result}")
    else:
        console.print(f"[green]Downloaded to:[/green] {result}")


@app.command()
def stats():
    """Show queue statistics."""
    c = _client()
    s = c.queue_stats()
    _print_json(s)


@app.command()
def delete(task_id: str = typer.Argument(..., help="Task ID")):
    """Delete a task."""
    c = _client()
    c.delete_task(task_id)
    console.print(f"[green]Deleted task[/green] {task_id}")


if __name__ == "__main__":
    app()
