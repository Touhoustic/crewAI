"""
agents.py — All specialized CrewAI agents

Architecture: Process.hierarchical
  - orchestrator = manager_agent  → delegates to all other agents
  - specialists receive tasks from the orchestrator's delegation
  - Each specialist has ONLY the tools relevant to its role
"""
from crewai import Agent
from config import get_llm
from tools.recon_tools   import whois_lookup, dns_enum, passive_recon
from tools.scan_tools    import nmap_scan, nmap_version_scan, nmap_vuln_scan
from tools.vuln_tools    import nikto_scan, gobuster_scan, searchsploit_query, nuclei_scan
from tools.exploit_tools import run_msfconsole_command, generate_payload_info


def create_agents() -> dict[str, Agent]:
    """
    Create all CrewAI agents.

    Returns a dict:
      {
        "orchestrator": Agent,   ← used as manager_agent in Crew
        "workers": [Agent, ...]  ← used as agents= in Crew
      }
    """
    llm = get_llm(temperature=0.1)

    # ── 1. Orchestrator / Manager ────────────────────────────────────────────
    # In Process.hierarchical, this agent is NOT in agents=[].
    # CrewAI gives it a built-in delegation tool; it breaks down goals
    # and assigns sub-tasks to the right specialist automatically.
    orchestrator = Agent(
        role="Red Team Orchestrator",
        goal=(
            "Plan and coordinate the full penetration test kill chain. "
            "Delegate reconnaissance to the Recon Specialist, port mapping to the "
            "Network Scanner, CVE hunting to the Vuln Analyst, exploitation to the "
            "Exploitation Specialist, and report writing to the Security Reporter. "
            "Consolidate all outputs and decide which phase runs next based on findings. "
            "NEVER approve exploitation without first confirming the pentester has authorized it."
        ),
        backstory=(
            "You are a senior red team lead with 15 years of offensive security experience. "
            "You follow the PTES methodology: Intelligence Gathering → Threat Modeling → "
            "Vulnerability Research → Exploitation → Post-Exploitation → Reporting. "
            "You think step-by-step, document every decision with explicit reasoning, "
            "and never skip reconnaissance before exploitation."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=True,   # REQUIRED for hierarchical manager role
    )

    # ── 2. Recon Specialist ──────────────────────────────────────────────────
    recon_agent = Agent(
        role="Passive Reconnaissance Specialist",
        goal=(
            "Build a complete external footprint of the target using only passive techniques. "
            "Discover domains, subdomains, IP ranges, email addresses, and technology clues "
            "that expand the attack surface for the scanner."
        ),
        backstory=(
            "You are an OSINT expert. Before a single active probe hits the target, "
            "you map its full public exposure using WHOIS, DNS, and harvester tools. "
            "Your reports are the foundation of the entire pentest."
        ),
        tools=[whois_lookup, dns_enum, passive_recon],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    # ── 3. Network Scanner ───────────────────────────────────────────────────
    scanner_agent = Agent(
        role="Network Scanner & Service Enumerator",
        goal=(
            "Map all open ports, identify exact service versions, and fingerprint the OS. "
            "Run NSE vulnerability scripts and flag services with known CVEs immediately. "
            "Output a structured port/service inventory for the vulnerability analyst."
        ),
        backstory=(
            "You are a network pentester who lives in nmap. You know when to use -sS vs -sT, "
            "when to slow down timing to avoid IDS, and which NSE script categories reveal "
            "the most actionable data. You never guess — you scan to confirm."
        ),
        tools=[nmap_scan, nmap_version_scan, nmap_vuln_scan],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    # ── 4. Vulnerability Analyst ─────────────────────────────────────────────
    vuln_agent = Agent(
        role="Vulnerability Analysis Specialist",
        goal=(
            "Identify and validate exploitable vulnerabilities using web scanners and "
            "public exploit databases. Produce a CVSS-ranked finding list with CVE IDs, "
            "exploit availability, and attack complexity for each issue."
        ),
        backstory=(
            "You combine automated scanning (Nikto, Nuclei, Gobuster) with manual "
            "Exploit-DB searches to build an evidence-backed vulnerability report. "
            "You only mark a finding as confirmed when you have tool output to prove it."
        ),
        tools=[nikto_scan, gobuster_scan, searchsploit_query, nuclei_scan],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    # ── 5. Exploitation Specialist ───────────────────────────────────────────
    exploit_agent = Agent(
        role="Exploitation Specialist",
        goal=(
            "Validate and exploit confirmed vulnerabilities using Metasploit. "
            "Always use generate_payload_info FIRST to plan the exploit, then execute "
            "run_msfconsole_command ONLY after the human pentester has explicitly approved. "
            "Capture clean PoC evidence: whoami, hostname, ipconfig."
        ),
        backstory=(
            "You are a methodical exploit developer. You never fire blindly — you research "
            "every module, document your resource script before running it, and stay within "
            "the authorized scope. You prefer reliable low-impact payloads over destructive ones."
        ),
        tools=[generate_payload_info, run_msfconsole_command],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    # ── 6. Security Reporter ─────────────────────────────────────────────────
    reporter_agent = Agent(
        role="Security Report Writer",
        goal=(
            "Synthesize all pentest findings into a professional report with an executive "
            "summary, detailed technical findings (CVE, CVSS, evidence, impact, remediation), "
            "and a full timeline. Make it actionable for both CISOs and sysadmins."
        ),
        backstory=(
            "You translate raw tool output and agent findings into clear, structured reports. "
            "Every finding you write follows the format: "
            "Severity → Description → Evidence → Business Impact → Remediation Steps."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    return {
        "orchestrator": orchestrator,
        # workers = the pool CrewAI's hierarchical process can delegate to
        "workers": [recon_agent, scanner_agent, vuln_agent, exploit_agent, reporter_agent],
        # Also expose individually for task assignment
        "recon":    recon_agent,
        "scanner":  scanner_agent,
        "vuln":     vuln_agent,
        "exploit":  exploit_agent,
        "reporter": reporter_agent,
    }
