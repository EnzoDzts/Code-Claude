"""
ONE-TIME SETUP — run this script once per deployment environment.

Usage:
    export ANTHROPIC_API_KEY=sk-ant-...
    export GITHUB_MCP_TOKEN=ghp_...   # GitHub PAT with repo + pull_request scopes
    python setup_vault.py

The script prints VAULT_ID to stdout.
Paste it into your .env or secrets manager before running webhook_handler.py.

To apply the YAML configs with the ant CLI first:
    ant beta:environments create --file pr-reviewer-env.environment.yaml
    ant beta:agents create --file pr-reviewer.agent.yaml
Then set ENV_ID and AGENT_ID from the output before running this script.
"""

import os
import anthropic

client = anthropic.Anthropic()

# -- Vault: stores the GitHub MCP OAuth credential --------------------
vault = client.beta.vaults.create(name="github-mcp-vault")
print(f"Created vault: {vault.id}")

client.beta.vaults.credentials.create(
    vault.id,
    display_name="GitHub MCP PAT",
    auth={
        "type": "mcp_oauth",
        "mcp_server_url": "https://api.githubcopilot.com/mcp/",
        "access_token": os.environ["GITHUB_MCP_TOKEN"],
        # No refresh block — long-lived PAT has no refresh capability.
        # Add an oauth_client block here when you switch to a full OAuth app.
    },
)
print(f"Stored GitHub MCP credential in vault {vault.id}")

print()
print("=== Save these to your .env / secrets manager ===")
print(f"VAULT_ID={vault.id}")
