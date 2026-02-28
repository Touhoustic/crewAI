"""
tracer.py — Complete decision & action traceability
Logs every agent decision, tool call, and human interaction
to a structured JSON report + colored console output.
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# ── ANSI color shortcuts via rich ─────────────────────────────────────────────
COLORS = {
    "orchestrator": "bold cyan",
    "recon":        "bold blue",
    "scanner":      "bold yellow",
    "vuln":         "bold magenta",
    "exploit":      "bold red",
    "reporter":     "bold green",
    "human":        "bold white",
    "system":       "dim white",
}


class DecisionTracer:
    """
    Central audit log for the Red Team Crew.
    Every event is appended to an in-memory list AND written to JSON.
    """

    def __init__(self, target: str, output_dir: str = "./reports"):
        self.target      = target
        self.session_id  = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_dir  = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.log_path    = self.output_dir / f"trace_{self.session_id}.json"
        self.events: list[dict] = []
        self.start_time  = time.time()

        self._log_event("SESSION_START", "system", {
            "target": target,
            "session_id": self.session_id,
        })
        console.print(Panel(
            f"[bold]Red Team Crew — Session {self.session_id}[/bold]\n"
            f"Target : [red]{target}[/red]\n"
            f"Log    : {self.log_path}",
            title="🔴 REDTEAM INIT",
            border_style="red"
        ))

    # ── Core logging ──────────────────────────────────────────────────────────

    def _log_event(self, event_type: str, agent: str, data: dict[str, Any]):
        event = {
            "ts":         datetime.now().isoformat(),
            "elapsed_s":  round(time.time() - self.start_time, 2),
            "event_type": event_type,
            "agent":      agent,
            **data,
        }
        self.events.append(event)
        self._flush()
        return event

    def _flush(self):
        with open(self.log_path, "w") as f:
            json.dump({
                "session_id": self.session_id,
                "target":     self.target,
                "events":     self.events,
            }, f, indent=2)

    # ── Public API ────────────────────────────────────────────────────────────

    def agent_decision(self, agent: str, reasoning: str, action: str):
        """Log an agent's reasoning → action decision."""
        color = COLORS.get(agent.lower(), "white")
        console.print(
            f"\n[{color}][{agent.upper()}][/{color}] "
            f"[dim]Decision:[/dim] {action}\n"
            f"  [dim italic]Reasoning: {reasoning[:200]}[/dim italic]"
        )
        return self._log_event("AGENT_DECISION", agent, {
            "reasoning": reasoning,
            "action":    action,
        })

    def tool_call(self, agent: str, tool: str, args: dict, result: str):
        """Log a tool invocation and its raw output."""
        color = COLORS.get(agent.lower(), "white")
        truncated = result[:500] + "…" if len(result) > 500 else result
        console.print(
            f"  [{color}]⚙ TOOL[/{color}]  [bold]{tool}[/bold]  args={args}\n"
            f"  [dim]→ {truncated}[/dim]"
        )
        return self._log_event("TOOL_CALL", agent, {
            "tool":   tool,
            "args":   args,
            "result": result,
        })

    def human_prompt(self, question: str) -> str:
        """Pause execution and ask the human pentester for input."""
        console.print(Panel(
            f"[bold yellow]❓ {question}[/bold yellow]",
            title="🧑 HUMAN INPUT REQUIRED",
            border_style="yellow"
        ))
        answer = input("  ▶ Your answer: ").strip()
        self._log_event("HUMAN_INPUT", "human", {
            "question": question,
            "answer":   answer,
        })
        console.print(f"  [bold white]✔ Recorded:[/bold white] {answer}\n")
        return answer

    def human_approval(self, action_description: str) -> bool:
        """
        Gate: ask human to approve or deny a dangerous action.
        Returns True if approved.
        """
        console.print(Panel(
            f"[bold red]⚠  APPROVAL REQUIRED[/bold red]\n\n"
            f"Agent wants to execute:\n[yellow]{action_description}[/yellow]\n\n"
            "[bold]Type [green]yes[/green] to proceed, anything else to SKIP[/bold]",
            title="🔐 HUMAN GATE",
            border_style="red"
        ))
        answer = input("  ▶ Approve? [yes/no]: ").strip().lower()
        approved = answer in ("yes", "y", "oui", "o")
        self._log_event("HUMAN_APPROVAL", "human", {
            "action":   action_description,
            "approved": approved,
        })
        status = "[green]APPROVED ✔[/green]" if approved else "[red]DENIED ✘[/red]"
        console.print(f"  → {status}\n")
        return approved

    def phase_start(self, phase: str):
        self._log_event("PHASE_START", "orchestrator", {"phase": phase})
        console.rule(f"[bold cyan]── PHASE: {phase.upper()} ──[/bold cyan]")

    def phase_end(self, phase: str, summary: str):
        self._log_event("PHASE_END", "orchestrator", {
            "phase":   phase,
            "summary": summary,
        })
        console.print(f"[bold cyan]✔ Phase [{phase}] complete:[/bold cyan] {summary}\n")

    def finding(self, agent: str, severity: str, title: str, detail: str):
        """Log a security finding."""
        sev_color = {"CRITICAL": "red", "HIGH": "red", "MEDIUM": "yellow",
                     "LOW": "green", "INFO": "blue"}.get(severity.upper(), "white")
        console.print(
            f"  [bold {sev_color}][{severity}][/bold {sev_color}] "
            f"[bold]{title}[/bold] — {detail[:200]}"
        )
        return self._log_event("FINDING", agent, {
            "severity": severity,
            "title":    title,
            "detail":   detail,
        })

    def summary_table(self):
        """Print a summary table of all findings."""
        findings = [e for e in self.events if e["event_type"] == "FINDING"]
        table = Table(title="📋 Findings Summary", show_lines=True)
        table.add_column("Severity",  style="bold")
        table.add_column("Title",     style="white")
        table.add_column("Agent",     style="dim")
        table.add_column("Timestamp", style="dim")
        for f in findings:
            sev = f["severity"].upper()
            color = {"CRITICAL": "red", "HIGH": "red",
                     "MEDIUM": "yellow", "LOW": "green"}.get(sev, "blue")
            table.add_row(f"[{color}]{sev}[/{color}]",
                          f["title"], f["agent"], f["ts"])
        console.print(table)
        console.print(f"\n[bold]Full trace saved to:[/bold] {self.log_path}")
