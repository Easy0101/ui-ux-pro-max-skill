#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Remote Terminal Control - Web-based terminal for UI/UX Pro Max search engine.

Usage:
    python3 remote_terminal.py [--port 8420] [--host 127.0.0.1]

Opens a browser-based terminal UI for running search commands remotely.
"""

import argparse
import json
import subprocess
import sys
import os
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

SCRIPT_DIR = Path(__file__).parent
HTML_FILE = SCRIPT_DIR / "remote_terminal.html"
DEFAULT_PORT = 8420
DEFAULT_HOST = "127.0.0.1"


class TerminalHandler(BaseHTTPRequestHandler):
    """HTTP handler for the remote terminal."""

    def log_message(self, format, *args):
        """Suppress default request logging for cleaner output."""
        pass

    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _send_html(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_FILE.read_bytes())

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path in ("/", "/index.html"):
            self._send_html()
        elif parsed.path == "/api/domains":
            self._send_json({
                "domains": ["style", "color", "chart", "landing", "product", "ux", "typography", "icons", "react", "web"],
                "stacks": [
                    "html-tailwind", "react", "nextjs", "astro", "vue",
                    "nuxtjs", "nuxt-ui", "svelte", "swiftui",
                    "react-native", "flutter", "shadcn", "jetpack-compose"
                ]
            })
        elif parsed.path == "/api/health":
            self._send_json({"status": "ok"})
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/api/exec":
            self.send_error(404)
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")

        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON"}, 400)
            return

        command = payload.get("command", "").strip()
        if not command:
            self._send_json({"error": "Empty command"}, 400)
            return

        # Parse the command into search.py arguments
        result = self._execute_command(command)
        self._send_json(result)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _execute_command(self, command):
        """Parse and execute a terminal command safely."""
        # Built-in commands
        cmd_lower = command.lower().strip()

        if cmd_lower in ("help", "?"):
            return {"type": "help", "output": self._help_text()}

        if cmd_lower == "clear":
            return {"type": "clear"}

        if cmd_lower in ("domains", "list domains"):
            return {"type": "info", "output": (
                "Available domains:\n"
                "  style       - UI styles (glassmorphism, minimalism, brutalism)\n"
                "  color       - Color palettes by product type\n"
                "  chart       - Chart types and library recommendations\n"
                "  landing     - Page structure and CTA strategies\n"
                "  product     - Product type recommendations\n"
                "  ux          - Best practices and anti-patterns\n"
                "  typography  - Font pairings with Google Fonts imports\n"
                "  icons       - Icon recommendations\n"
                "  react       - React performance guidelines\n"
                "  web         - Web interface best practices"
            )}

        if cmd_lower in ("stacks", "list stacks"):
            return {"type": "info", "output": (
                "Available stacks:\n"
                "  html-tailwind, react, nextjs, astro, vue, nuxtjs,\n"
                "  nuxt-ui, svelte, swiftui, react-native, flutter,\n"
                "  shadcn, jetpack-compose"
            )}

        # Parse search command
        args = self._parse_command(command)
        if "error" in args:
            return {"type": "error", "output": args["error"]}

        # Execute search.py
        try:
            cmd = [sys.executable, str(SCRIPT_DIR / "search.py")]
            cmd.append(args["query"])

            if args.get("stack"):
                cmd.extend(["--stack", args["stack"]])
            elif args.get("domain"):
                cmd.extend(["--domain", args["domain"]])

            if args.get("max_results"):
                cmd.extend(["--max-results", str(args["max_results"])])

            if args.get("json"):
                cmd.append("--json")

            if args.get("design_system"):
                cmd.append("--design-system")
                if args.get("project_name"):
                    cmd.extend(["--project-name", args["project_name"]])

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(SCRIPT_DIR)
            )

            output = result.stdout
            if result.returncode != 0:
                output = result.stderr or f"Command failed with exit code {result.returncode}"
                return {"type": "error", "output": output}

            return {"type": "result", "output": output}

        except subprocess.TimeoutExpired:
            return {"type": "error", "output": "Command timed out (30s limit)"}
        except Exception as e:
            return {"type": "error", "output": f"Execution error: {str(e)}"}

    def _parse_command(self, command):
        """Parse user command into search arguments."""
        parts = command.strip().split()

        if not parts:
            return {"error": "Empty command. Type 'help' for usage."}

        # Handle "search <query>" prefix
        if parts[0].lower() == "search":
            parts = parts[1:]

        if not parts:
            return {"error": "Missing query. Usage: search <query> [--domain <d>] [--stack <s>]"}

        args = {"query": "", "domain": None, "stack": None, "max_results": None,
                "json": False, "design_system": False, "project_name": None}

        i = 0
        query_parts = []
        while i < len(parts):
            p = parts[i]
            if p in ("--domain", "-d") and i + 1 < len(parts):
                args["domain"] = parts[i + 1]
                i += 2
            elif p in ("--stack", "-s") and i + 1 < len(parts):
                args["stack"] = parts[i + 1]
                i += 2
            elif p in ("--max-results", "-n") and i + 1 < len(parts):
                try:
                    args["max_results"] = int(parts[i + 1])
                except ValueError:
                    pass
                i += 2
            elif p == "--json":
                args["json"] = True
                i += 1
            elif p in ("--design-system", "-ds"):
                args["design_system"] = True
                i += 1
            elif p in ("--project-name", "-p") and i + 1 < len(parts):
                args["project_name"] = parts[i + 1]
                i += 2
            else:
                query_parts.append(p)
                i += 1

        args["query"] = " ".join(query_parts)
        if not args["query"]:
            return {"error": "Missing query. Usage: search <query> [--domain <d>] [--stack <s>]"}

        return args

    def _help_text(self):
        return (
            "UI/UX Pro Max - Remote Terminal\n"
            "================================\n\n"
            "Search commands:\n"
            "  <query>                       Auto-detect domain and search\n"
            "  <query> --domain <d>          Search specific domain\n"
            "  <query> --stack <s>           Search stack guidelines\n"
            "  <query> -n <N>                Limit results (default: 3)\n"
            "  <query> --json                Output as JSON\n"
            "  <query> --design-system       Generate design system\n\n"
            "Built-in commands:\n"
            "  help, ?                       Show this help\n"
            "  domains                       List available domains\n"
            "  stacks                        List available stacks\n"
            "  clear                         Clear terminal\n\n"
            "Examples:\n"
            "  glassmorphism\n"
            "  dark mode --domain style\n"
            "  saas dashboard --domain product\n"
            "  color palette ecommerce --domain color\n"
            "  routing --stack nextjs\n"
            "  modern saas --design-system -p MyApp"
        )


def main():
    parser = argparse.ArgumentParser(description="UI/UX Pro Max Remote Terminal")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Port (default: {DEFAULT_PORT})")
    parser.add_argument("--host", type=str, default=DEFAULT_HOST, help=f"Host (default: {DEFAULT_HOST})")
    parser.add_argument("--no-browser", action="store_true", help="Don't open browser automatically")
    args = parser.parse_args()

    server = HTTPServer((args.host, args.port), TerminalHandler)
    url = f"http://{args.host}:{args.port}"

    print(f"{'=' * 50}")
    print(f"  UI/UX Pro Max - Remote Terminal Control")
    print(f"  Running at: {url}")
    print(f"  Press Ctrl+C to stop")
    print(f"{'=' * 50}")

    if not args.no_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()
