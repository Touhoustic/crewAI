"""
tools/recon_tools.py — Passive reconnaissance wrappers
"""
import subprocess
import shlex
from crewai.tools import tool


def _run(cmd: str, timeout: int = 300, max_chars: int = 2000) -> str:
    try:
        result = subprocess.run(
            shlex.split(cmd),
            capture_output=True, text=True, timeout=timeout
        )
        output = result.stdout.strip() or result.stderr.strip() or f"[exit {result.returncode}]"
        if len(output) > max_chars:
            output = output[:max_chars] + f"\n... [truncated — {len(output)} chars total]"
        return output
    except subprocess.TimeoutExpired:
        return f"[TIMEOUT after {timeout}s]"
    except FileNotFoundError as e:
        return f"[Tool not found: {e}]"
    except Exception as e:
        return f"[Error: {e}]"


@tool("WHOIS Lookup")
def whois_lookup(target: str) -> str:
    """
    Perform a WHOIS lookup on a domain or IP.
    Returns registrar info, creation/expiry dates, name servers.
    Input: domain or IP address string.
    """
    return _run(f"whois {target}", timeout=30)


@tool("DNS Enumeration")
def dns_enum(target: str) -> str:
    """
    Run full DNS enumeration against a target domain.
    Discovers subdomains, MX, NS, A, AAAA, TXT records.
    Input: domain name (e.g. 'example.com').
    """
    # Try dnsenum first, fallback to host
    out = _run(f"dnsenum --noreverse --nocolor {target}", timeout=120)
    if "Tool not found" in out:
        out = _run(f"host -a {target}", timeout=15)
    return out


@tool("Passive Recon (theHarvester)")
def passive_recon(target: str) -> str:
    """
    Run passive OSINT with theHarvester.
    Discovers emails, hosts, and subdomains from public sources.
    Input: domain name (e.g. 'example.com').
    """
    return _run(
        f"theHarvester -d {target} -b bing,google,certspotter -l 100",
        timeout=120
    )
