"""
crew.py — CrewAI Red Team Crew

CrewAI features used:
  Process.hierarchical    → orchestrator=manager_agent, delegates to workers
  step_callback           → fires on EVERY agent step (LLM call or tool use)
  task_callback           → fires after EVERY task completes (TaskOutput object)
  human_input=True        → on exploit task, CrewAI pauses for pentester input
  context=[]              → automatic output chaining between tasks
  output_file=            → report written to disk by CrewAI
"""
from crewai import Crew, Process
from crewai.types.usage_metrics import UsageMetrics

from agents import create_agents
from tasks  import create_tasks
from tracer import DecisionTracer


class RedTeamCrew:
    """
    Orchestrates the pentest kill chain using CrewAI's hierarchical process.

    Flow:
      Orchestrator (manager_agent)
          ├─ delegates → Recon Specialist       [whois, dnsenum, theHarvester]
          ├─ delegates → Network Scanner        [nmap x3]
          ├─ delegates → Vuln Analyst           [nikto, gobuster, nuclei, searchsploit]
          ├─ delegates → Exploitation Specialist [msf] ← human_input gate
          └─ delegates → Security Reporter      [synthesis]
    """

    def __init__(self, target: str, scope: str, output_dir: str = "./reports"):
        self.target  = target
        self.scope   = scope
        self.tracer  = DecisionTracer(target=target, output_dir=output_dir)
        self.agents  = create_agents()
        self.tasks   = create_tasks(self.agents, target, scope)

    # ── CrewAI Callbacks ───────────────────────────────────────────────────

    def _step_callback(self, step_output):
        """
        Fires after EVERY individual agent step:
        LLM reasoning, tool call, or delegation event.
        Gives granular trace of what each agent is thinking/doing.
        """
        # step_output is an AgentAction or AgentFinish from LangChain
        agent_name = getattr(step_output, "agent", "unknown")
        tool       = getattr(step_output, "tool", None)
        tool_input = getattr(step_output, "tool_input", None)
        output     = getattr(step_output, "output", None) or getattr(step_output, "return_values", {})

        if tool:
            # It's a tool call step
            self.tracer.tool_call(
                agent=str(agent_name),
                tool=str(tool),
                args={"input": str(tool_input)[:300]},
                result=str(output)[:800],
            )
        else:
            # It's a reasoning/planning step
            thought = str(output)[:400] if output else "..."
            self.tracer.agent_decision(
                agent=str(agent_name),
                reasoning=thought,
                action="Reasoning step (no tool call)",
            )

    def _task_callback(self, task_output):
        """
        Fires after each Task completes.
        task_output is a crewai.TaskOutput with:
          .raw        → string output
          .agent      → agent role string
          .task_id    → UUID
          .pydantic   → structured output (if output_pydantic used)
        """
        agent_name  = getattr(task_output, "agent",   "unknown")
        raw_output  = getattr(task_output, "raw",     "")
        task_name   = getattr(task_output, "name",    "unknown task")

        # Log phase completion
        self.tracer.phase_end(
            phase=f"{agent_name} — {task_name}",
            summary=str(raw_output)[:400],
        )

        # Auto-detect severity keywords in output and log as findings
        output_upper = str(raw_output).upper()
        for severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
            if severity in output_upper:
                # Extract a brief title from the first occurrence
                idx   = output_upper.find(severity)
                snip  = raw_output[max(0, idx-20): idx+80].strip()
                self.tracer.finding(
                    agent=str(agent_name),
                    severity=severity,
                    title=f"{severity} finding in {task_name}",
                    detail=snip,
                )

    # ── Pre-flight human confirmation ──────────────────────────────────────

    def _preflight(self) -> int:
        """
        Before any agent runs:
        1. Confirm authorized scope
        2. Select test depth (controls which tasks are active)
        """
        self.tracer.phase_start("Pre-flight Checks")

        confirm = self.tracer.human_prompt(
            f"Target  : {self.target}\n"
            f"Scope   : {self.scope}\n\n"
            "Do you have explicit WRITTEN authorization to test this target? (yes/no)"
        )
        if confirm.lower() not in ("yes", "y", "oui", "o"):
            raise PermissionError(
                "Authorization not confirmed. Aborting.\n"
                "Only pentest systems you own or have written permission to test."
            )

        depth = self.tracer.human_prompt(
            "Select test depth:\n"
            "  1 = Recon + Scan only            (safe, no exploitation)\n"
            "  2 = Recon + Scan + Vuln analysis  (no active exploitation)\n"
            "  3 = Full pentest                  (exploit phase requires your approval)\n"
            "Enter 1, 2, or 3:"
        )
        return int(depth) if depth in ("1", "2", "3") else 2

    # ── Main entrypoint ────────────────────────────────────────────────────

    def run(self):
        try:
            depth        = self._preflight()
            active_tasks = self.tasks[:depth+1] if depth < 3 else self.tasks

            # ── Build the Crew with Process.hierarchical ─────────────────
            # manager_agent = orchestrator (NOT in agents=[])
            # agents=[workers] = the pool the manager can delegate to
            # step_callback   = fires on every LLM call / tool invocation
            # task_callback   = fires after each Task finishes
            crew = Crew(
                agents=self.agents["workers"],          # Specialists pool
                tasks=active_tasks,
                manager_agent=self.agents["orchestrator"],  # Hierarchical manager
                process=Process.hierarchical,           # ← Real CrewAI orchestration
                verbose=False,                           # Shows agent reasoning
                step_callback=self._step_callback,      # Granular tool trace
                task_callback=self._task_callback,
                max_rpm=8,      # Per-task summary
            )

            self.tracer.phase_start("Crew Kickoff")
            result = crew.kickoff()
            self.tracer.phase_end("Crew Kickoff", "All tasks completed.")
            self.tracer.summary_table()
            return result

        except PermissionError as e:
            print(f"\n[ABORT] {e}")
            raise
        except KeyboardInterrupt:
            self.tracer.phase_end("ABORTED", "User interrupted (Ctrl+C)")
            print("\n[INFO] Partial trace saved.")

