"""
tasks.py — CrewAI Task definitions for each pentest phase

Key CrewAI features used:
  - context=[...]        → output of listed tasks fed as input to this task
  - human_input=True     → CrewAI natively pauses and asks the pentester before
                           the agent acts on that task's result
  - output_file="..."    → CrewAI writes the final task output to disk
  - agent=               → explicit agent assignment (works in hierarchical too,
                           orchestrator can still re-delegate internally)
"""
from crewai import Task


def create_tasks(agents: dict, target: str, scope: str) -> list[Task]:
    """
    Build the ordered task chain.
    context= chaining means each phase automatically receives
    the structured output of all previous phases.
    """
    recon = agents["recon"]
    scan  = agents["scanner"]
    vuln  = agents["vuln"]
    expl  = agents["exploit"]
    rep   = agents["reporter"]

    # ── Task 1: Passive Reconnaissance ────────────────────────────────────
    task_recon = Task(
        description=(
            f"Perform complete passive reconnaissance on: {target}\n"
            f"Authorized scope: {scope}\n\n"
            "Execute ALL of the following tools in order:\n"
            "1. whois_lookup({target}) — registrant info, IP ranges, name servers\n"
            "2. dns_enum({target})     — subdomains, A/MX/NS/TXT records\n"
            "3. passive_recon({target}) — emails, hosts via theHarvester\n\n"
            "Compile a structured report with:\n"
            "- All discovered IP addresses and ranges\n"
            "- All subdomains and hostnames\n"
            "- Email addresses found\n"
            "- Technology hints (CMS, mail server, CDN, etc.)\n"
            "- Recommended IPs/hosts to scan in the next phase"
        ).replace("{target}", target),
        expected_output=(
            "Structured recon report in markdown:\n"
            "| Category | Discovered values |\n"
            "with sections for IPs, subdomains, emails, tech stack, "
            "and a **Scan Targets** section listing prioritized IPs/hosts."
        ),
        agent=recon,
        # human_input=False — recon is passive, no gate needed
    )

    # ── Task 2: Network Scanning ───────────────────────────────────────────
    task_scan = Task(
        description=(
            f"Map the network attack surface of: {target}\n\n"
            "Using the recon report's Scan Targets, execute:\n"
            f"1. nmap_scan(target='{target}', ports='top1000')\n"
            f"2. nmap_version_scan(target='{target}', ports='<open ports from step 1>')\n"
            f"3. nmap_vuln_scan(target='{target}', ports='<open ports from step 1>')\n\n"
            "Document for every open port:\n"
            "- Port / Protocol / State\n"
            "- Service name and exact banner version\n"
            "- OS fingerprint (if available)\n"
            "- Any NSE script findings\n"
            "⚠ Flag immediately any service with a known critical CVE."
        ),
        expected_output=(
            "Port/service inventory table:\n"
            "| Port | Service | Version | NSE findings |\n"
            "followed by an OS fingerprint line and a "
            "**Critical Flags** section for any immediately dangerous services."
        ),
        agent=scan,
        context=[task_recon],    # Gets full recon output as context
    )

    # ── Task 3: Vulnerability Analysis ────────────────────────────────────
    task_vuln = Task(
        description=(
            f"Analyze vulnerabilities across the attack surface of: {target}\n\n"
            "For each service discovered by the scanner:\n"
            "1. Run searchsploit_query('<service> <version>') for every versioned service\n"
            "2. For HTTP/HTTPS ports: run nikto_scan + gobuster_scan + nuclei_scan\n"
            "3. Cross-reference all version strings against known CVEs\n\n"
            "For EVERY vulnerability found provide:\n"
            "- CVE ID (if applicable)\n"
            "- CVSS score and severity level\n"
            "- Whether a public exploit exists (Y/N + searchsploit path)\n"
            "- Attack complexity (Low/Medium/High)\n"
            "- One-line description\n\n"
            "Sort the final list by: (exploitability × severity) descending."
        ),
        expected_output=(
            "Prioritized vulnerability list:\n"
            "| # | CVE | CVSS | Severity | Exploit? | Complexity | Description |\n"
            "Sorted highest-priority first. Include a **Top 3 Attack Vectors** summary."
        ),
        agent=vuln,
        context=[task_recon, task_scan],
    )

    # ── Task 4: Exploitation  ← HUMAN GATE via human_input=True ───────────
    # CrewAI will pause here and present the agent's plan to the pentester.
    # The pentester types feedback/approval before the agent executes.
    task_exploit = Task(
        description=(
            f"Attempt controlled exploitation of confirmed vulnerabilities on: {target}\n\n"
            "WORKFLOW (strict order):\n"
            "1. Select the top vulnerability from the vuln analyst's report\n"
            "2. Call generate_payload_info('<msf_module>') to research the exploit\n"
            "3. Write the complete msfconsole resource script (show it to the human)\n"
            "   ── HUMAN APPROVAL HAPPENS HERE (human_input=True) ──\n"
            "4. If approved: call run_msfconsole_command('<resource_script_content>')\n"
            "5. Capture evidence: session info, whoami, hostname output\n"
            "6. Repeat for next vulnerability if time permits\n\n"
            "Always start with lowest-risk, highest-confidence exploit first.\n"
            "Do NOT run destructive payloads. Use generic/cmd shells only."
        ),
        expected_output=(
            "Exploitation log:\n"
            "| # | Vuln | Module | Status | Evidence |\n"
            "With session details for successful exploits and "
            "a **Post-Exploitation Summary** section."
        ),
        agent=expl,
        context=[task_vuln],
        human_input=True,   # ← CrewAI pauses here for pentester review
    )

    # ── Task 5: Final Report ───────────────────────────────────────────────
    task_report = Task(
        description=(
            f"Write a complete penetration test report for: {target}\n\n"
            "## Required sections:\n\n"
            "### 1. Executive Summary\n"
            "   - Overall risk rating (Critical / High / Medium / Low)\n"
            "   - Finding counts by severity\n"
            "   - Top 3 critical issues in plain language\n"
            "   - Business impact statement\n\n"
            "### 2. Methodology & Scope\n"
            "   - Authorized scope and rules of engagement\n"
            "   - Phases executed and tools used\n"
            "   - Timeline\n\n"
            "### 3. Technical Findings\n"
            "   For each finding:\n"
            "   **[SEVERITY] Finding Title**\n"
            "   - CVE / CVSS\n"
            "   - Description\n"
            "   - Evidence (tool output excerpt)\n"
            "   - Business impact\n"
            "   - Remediation (specific, actionable)\n\n"
            "### 4. Risk Matrix\n"
            "   Likelihood × Impact table\n\n"
            "### 5. Appendix\n"
            "   - Raw tool output references\n"
            "   - Agent decision trace summary"
        ),
        expected_output=(
            "Complete pentest report in markdown, minimum 800 words, "
            "with all 5 sections filled. Every finding must have a concrete remediation step."
        ),
        agent=rep,
        context=[task_recon, task_scan, task_vuln, task_exploit],
        output_file="reports/pentest_report.md",   # CrewAI writes output automatically
    )

    return [task_recon, task_scan, task_vuln, task_exploit, task_report]

