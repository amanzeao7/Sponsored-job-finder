# UK Sponsor Scraper

A Python CLI tool that scrapes the UK Government's [Register of Licensed Sponsors](https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers), filters for software/tech companies offering Skilled Worker visas, and stores the results in a PostgreSQL database with deduplication.

## Features

- Automatically fetches the latest sponsor list from gov.uk
- Parses CSV and Excel files
- Filters for tech/software companies using keyword matching
- Filters for Skilled Worker visa sponsors
- Stores data in PostgreSQL with deduplication (upsert)
- Search functionality with multiple output formats
- Docker support for easy deployment

## Installation

### Using pip

```bash
pip install -r requirements.txt
pip install -e .
```

### Using Docker

```bash
docker build -t uk-sponsor-scraper .
```

## Configuration

Set database connection via environment variables or CLI flags:

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=sponsors
export DB_USER=postgres
export DB_PASSWORD=yourpassword
```

Or use a `.env` file (copy from `.env.example`).

## Usage

### Initialize the database

```bash
uk-sponsor-scraper init-db
```

### Scrape and store sponsors

```bash
# Scrape tech companies with Skilled Worker visas (default)
uk-sponsor-scraper scrape

# Scrape all companies
uk-sponsor-scraper scrape --all --any-route

# Dry run (don't save to database)
uk-sponsor-scraper scrape --dry-run
```

### Search sponsors

```bash
# Search by name
uk-sponsor-scraper search -q "software"

# Search by town
uk-sponsor-scraper search -t "London"

# Output as JSON
uk-sponsor-scraper search -q "tech" --format json

# Output as CSV
uk-sponsor-scraper search -q "data" --format csv
```

### View statistics

```bash
uk-sponsor-scraper stats
```

## Docker Compose

Run with PostgreSQL using Docker Compose:

```bash
# Start PostgreSQL
docker-compose up -d db

# Run the scraper
docker-compose run scraper scrape

# Search
docker-compose run scraper search -q "software"
```

## CLI Reference

```
Usage: uk-sponsor-scraper [OPTIONS] COMMAND [ARGS]...

Options:
  --version           Show the version and exit.
  --db-host TEXT      PostgreSQL host
  --db-port INTEGER   PostgreSQL port
  --db-name TEXT      Database name
  --db-user TEXT      Database user
  --db-password TEXT  Database password
  --help              Show this message and exit.

Commands:
  init-db  Initialize the database schema.
  scrape   Scrape the UK sponsor list and store in database.
  search   Search sponsors in the database.
  stats    Show database statistics.
```

## Tech Company Keywords

The filter identifies tech companies using keywords including:
- software, technology, digital, computing, IT, data, cloud
- AI, machine learning, analytics, big data
- fintech, healthtech, edtech, and other *tech variants
- cybersecurity, network, infrastructure
- gaming, robotics, automation
- And many more...

## License

MIT License
