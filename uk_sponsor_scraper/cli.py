"""CLI module using Click for the UK Sponsor Scraper."""

import click
import os
import sys
from dotenv import load_dotenv

from . import __version__
from .scraper import scrape_sponsors, fetch_download_url
from .filters import filter_tech_sponsors
from .database import (
    get_connection,
    init_database,
    upsert_sponsors,
    get_sponsor_count,
    search_sponsors
)


# Load environment variables
load_dotenv()


def get_db_config(ctx: click.Context) -> dict:
    """Get database configuration from context or environment."""
    return {
        "host": ctx.obj.get("db_host") or os.getenv("DB_HOST", "localhost"),
        "port": int(ctx.obj.get("db_port") or os.getenv("DB_PORT", "5432")),
        "database": ctx.obj.get("db_name") or os.getenv("DB_NAME", "sponsors"),
        "user": ctx.obj.get("db_user") or os.getenv("DB_USER", "postgres"),
        "password": ctx.obj.get("db_password") or os.getenv("DB_PASSWORD", ""),
    }


@click.group()
@click.version_option(version=__version__, prog_name="uk-sponsor-scraper")
@click.option("--db-host", envvar="DB_HOST", help="PostgreSQL host")
@click.option("--db-port", envvar="DB_PORT", default=5432, help="PostgreSQL port")
@click.option("--db-name", envvar="DB_NAME", default="sponsors", help="Database name")
@click.option("--db-user", envvar="DB_USER", default="postgres", help="Database user")
@click.option("--db-password", envvar="DB_PASSWORD", help="Database password")
@click.pass_context
def cli(ctx, db_host, db_port, db_name, db_user, db_password):
    """
    UK Sponsor Scraper - Scrape UK Government licensed sponsor list.

    Downloads the official sponsor register, filters for tech/software companies
    offering Skilled Worker visas, and stores results in PostgreSQL.
    """
    ctx.ensure_object(dict)
    ctx.obj["db_host"] = db_host
    ctx.obj["db_port"] = db_port
    ctx.obj["db_name"] = db_name
    ctx.obj["db_user"] = db_user
    ctx.obj["db_password"] = db_password


@cli.command()
@click.pass_context
def init_db(ctx):
    """Initialize the database schema."""
    click.echo("Initializing database...")

    try:
        config = get_db_config(ctx)
        conn = get_connection(**config)
        init_database(conn)
        conn.close()
        click.echo(click.style("Database initialized successfully!", fg="green"))
    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg="red"), err=True)
        sys.exit(1)


@cli.command()
@click.option("--tech-only/--all", default=True, help="Filter for tech companies only")
@click.option("--skilled-worker/--any-route", default=True, help="Filter for Skilled Worker visas")
@click.option("--dry-run", is_flag=True, help="Parse and filter without saving to database")
@click.option("--timeout", default=60, help="HTTP timeout in seconds")
@click.option("--file-url", help="Direct URL to the sponsor list file (skip page scraping)")
@click.pass_context
def scrape(ctx, tech_only, skilled_worker, dry_run, timeout, file_url):
    """Scrape the UK sponsor list and store in database."""
    click.echo("Starting scrape...")

    try:
        # Fetch and parse sponsors
        if file_url:
            click.echo(f"Using provided URL: {file_url}")
        else:
            click.echo("Fetching download URL from gov.uk...")
            file_url = fetch_download_url(timeout)
            click.echo(f"Found: {file_url}")

        click.echo("Downloading sponsor list...")
        sponsors = scrape_sponsors(timeout=timeout, file_url=file_url)
        click.echo(f"Parsed {len(sponsors)} total sponsors")

        # Apply filters
        if tech_only:
            sponsors = filter_tech_sponsors(sponsors, skilled_worker_only=skilled_worker)
            click.echo(f"Filtered to {len(sponsors)} tech companies")

        if dry_run:
            click.echo("\n--- DRY RUN: First 10 results ---")
            for sponsor in sponsors[:10]:
                click.echo(f"  - {sponsor['organisation_name']} ({sponsor['town_city']})")
            click.echo(f"\nTotal: {len(sponsors)} sponsors would be saved")
            return

        # Save to database
        click.echo("Saving to database...")
        config = get_db_config(ctx)
        conn = get_connection(**config)
        init_database(conn)

        result = upsert_sponsors(conn, sponsors)
        total = get_sponsor_count(conn)
        conn.close()

        click.echo(click.style(
            f"Done! Inserted: {result['inserted']}, Updated: {result['updated']}, Total in DB: {total}",
            fg="green"
        ))

    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg="red"), err=True)
        sys.exit(1)


@cli.command()
@click.option("--query", "-q", help="Search by organisation name")
@click.option("--town", "-t", help="Filter by town/city")
@click.option("--limit", "-l", default=20, help="Maximum results to show")
@click.option("--format", "output_format", type=click.Choice(["table", "csv", "json"]), default="table")
@click.pass_context
def search(ctx, query, town, limit, output_format):
    """Search sponsors in the database."""
    try:
        config = get_db_config(ctx)
        conn = get_connection(**config)
        results = search_sponsors(conn, query=query, town=town, limit=limit)
        conn.close()

        if not results:
            click.echo("No sponsors found matching your criteria.")
            return

        if output_format == "json":
            import json
            click.echo(json.dumps(results, indent=2))

        elif output_format == "csv":
            import csv
            import io
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
            click.echo(output.getvalue())

        else:  # table
            click.echo(f"\n{'Organisation':<50} {'Town/City':<20} {'Route':<20}")
            click.echo("-" * 90)
            for r in results:
                name = r['organisation_name'][:48] + '..' if len(r['organisation_name']) > 50 else r['organisation_name']
                town = r['town_city'][:18] + '..' if len(r['town_city']) > 20 else r['town_city']
                route = r['route'][:18] + '..' if len(r['route']) > 20 else r['route']
                click.echo(f"{name:<50} {town:<20} {route:<20}")

            click.echo(f"\nShowing {len(results)} results")

    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg="red"), err=True)
        sys.exit(1)


@cli.command()
@click.pass_context
def stats(ctx):
    """Show database statistics."""
    try:
        config = get_db_config(ctx)
        conn = get_connection(**config)
        total = get_sponsor_count(conn)
        conn.close()

        click.echo(f"Total sponsors in database: {total}")

    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg="red"), err=True)
        sys.exit(1)


def main():
    """Entry point for the CLI."""
    cli(obj={})


if __name__ == "__main__":
    main()
