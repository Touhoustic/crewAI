"""
tools/scan_tools.py — Network scanning wrappers (nmap)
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


@tool("Nmap Port Scan")
def nmap_scan(target: str, ports: str = "1-1000") -> str:
    """
    Run an nmap SYN scan to discover open ports.
    Args:
      target: IP address, hostname, or CIDR range.
      ports:  Port range (default '1-1000'). Use 'top1000' for top ports.
    """
    port_arg = "--top-ports 1000" if ports == "top1000" else f"-p {ports}"
    return _run(f"nmap -sS -T4 {port_arg} --open {target}", timeout=300)


@tool("Nmap Service/Version Detection")
def nmap_version_scan(target: str, ports: str = "") -> str:
    """
    Run nmap version detection (-sV) and OS fingerprinting (-O) on specific ports.
    Args:
      target: IP address or hostname.
      ports:  Comma-separated ports (e.g. '22,80,443'). Empty = common ports.
    """
    port_arg = f"-p {ports}" if ports else "--top-ports 100"
    return _run(f"nmap -sV -O --version-intensity 7 {port_arg} {target}", timeout=240)


@tool("Nmap Vulnerability Scripts")
def nmap_vuln_scan(target: str, ports: str = "") -> str:
    """
    Run nmap with vuln/safe NSE scripts to identify known vulnerabilities.
    Args:
      target: IP address or hostname.
      ports:  Comma-separated ports. Empty = common ports.
    """
    port_arg = f"-p {ports}" if ports else "--top-ports 100"
    return _run(
        f"nmap --script vuln,safe -sV {port_arg} {target}",
        timeout=360
    )
