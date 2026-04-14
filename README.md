# issuebot

A bot that automatically handles GitHub issues by reading them, implementing fixes, and committing changes.

## How to run

```sh
# Install dependencies (if any)
npm install

# Start the bot
npm start
```

## Configuration

The bot is configured via environment variables:

| Variable | Description |
|----------|-------------|
| `GITHUB_TOKEN` | Personal access token with repo permissions |
| `GITHUB_REPO` | Target repository in `owner/repo` format |

Set these in a `.env` file or export them in your shell before running.
