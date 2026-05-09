"""
PR-reviewer webhook handler — called once per pull_request event.

Required environment variables:
    ANTHROPIC_API_KEY  — Anthropic API key
    AGENT_ID           — ID returned by `ant beta:agents create`
    ENV_ID             — ID returned by `ant beta:environments create`
    VAULT_ID           — ID printed by setup_vault.py

Typical invocation (e.g. from a GitHub webhook receiver):
    result = handle_pr_event(pr_number=42, repo="acme/my-service")
"""

import os
import anthropic

client = anthropic.Anthropic()

AGENT_ID = os.environ["AGENT_ID"]
ENV_ID   = os.environ["ENV_ID"]
VAULT_ID = os.environ["VAULT_ID"]


def run_ci_check(repo: str, branch: str) -> str:
    """
    Trigger your CI system and return pass/fail status + relevant log lines.

    Replace this stub with a call to GitHub Actions, CircleCI, Jenkins, etc.
    Must return a plain-text string the agent can read.
    Raise an exception to signal a hard failure — the handler will mark it as
    is_error=True so the agent can decide how to proceed.
    """
    raise NotImplementedError(
        f"Implement run_ci_check for repo={repo!r} branch={branch!r}"
    )


def handle_pr_event(pr_number: int, repo: str) -> str:
    """
    Open a managed-agent session, stream events, handle the run_ci_check
    custom tool, and return the agent's final text output.
    """
    session = client.beta.sessions.create(
        agent=AGENT_ID,
        environment_id=ENV_ID,
        vault_ids=[VAULT_ID],
        title=f"Review PR #{pr_number} in {repo}",
    )

    output_parts: list[str] = []

    # Open the SSE stream BEFORE sending the kickoff message so no early
    # events are missed.
    with client.beta.sessions.events.stream(session_id=session.id) as stream:
        client.beta.sessions.events.send(
            session_id=session.id,
            events=[{
                "type": "user.message",
                "content": [{"type": "text", "text": f"Review PR #{pr_number} in {repo}"}],
            }],
        )

        for event in stream:
            # Collect assistant text
            if event.type == "agent.message":
                for block in event.content:
                    if block.type == "text":
                        output_parts.append(block.text)

            # Execute the custom CI tool and return the result
            elif event.type == "agent.custom_tool_use" and event.name == "run_ci_check":
                try:
                    result = run_ci_check(
                        repo=event.input["repo"],
                        branch=event.input["branch"],
                    )
                    is_error = False
                except Exception as exc:
                    result = str(exc)
                    is_error = True

                client.beta.sessions.events.send(
                    session_id=session.id,
                    events=[{
                        "type": "user.custom_tool_result",
                        "custom_tool_use_id": event.id,
                        "content": [{"type": "text", "text": result}],
                        "is_error": is_error,
                    }],
                )

            # Terminal state — session finished
            elif event.type == "session.status_terminated":
                break

            # Idle state — only break when the agent is truly done;
            # stay in the loop while it is waiting for a tool result.
            elif event.type == "session.status_idle":
                if event.stop_reason.type != "requires_action":
                    break

    return "\n".join(output_parts)


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        print("Usage: python webhook_handler.py <pr_number> <owner/repo>")
        sys.exit(1)

    pr_num = int(sys.argv[1])
    repo_slug = sys.argv[2]
    print(handle_pr_event(pr_number=pr_num, repo=repo_slug))
