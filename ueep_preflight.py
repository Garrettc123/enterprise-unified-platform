"""Bounded UEEP observation path; never performs infrastructure sync."""
import argparse
import json
from datetime import datetime, timezone
from urllib.request import HTTPRedirectHandler, Request, build_opener

RHNS = "https://rhns-governed-worker-production.up.railway.app"
TARGETS = {"health": ("/health", {"alive": True, "service": "rhns-agent-runtime"}),
           "ready": ("/ready", {"ready": True, "external_actions_enabled": False})}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(path):
    if path not in {spec[0] for spec in TARGETS.values()}:
        raise ValueError("route denied")
    request = Request(RHNS + path, method="GET", headers={"Accept": "application/json"})
    with build_opener(NoRedirect()).open(request, timeout=5) as response:
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise ValueError("unexpected response")
        raw = response.read(8193)
    if len(raw) > 8192:
        raise ValueError("oversized response")
    return json.loads(raw)


def evaluate(reader=fetch):
    checks = {}
    for name, (path, expected) in TARGETS.items():
        try:
            body = reader(path)
            ok = isinstance(body, dict) and all(type(body.get(k)) is type(v) and body[k] == v for k, v in expected.items())
            checks[name] = "remote_reported_pass" if ok else "unverified"
        except Exception:
            checks[name] = "unreachable_or_invalid"
    passed = all(x == "remote_reported_pass" for x in checks.values())
    return {"schema": "ueep-preflight/v1", "observed_at": datetime.now(timezone.utc).isoformat(),
            "source": RHNS, "checks": checks, "rhns_preflight_pass": passed,
            "qih_runtime_verified": False, "ha_verified": False, "full_stack_ready": False,
            "external_actions_enabled": False, "settlement_proven": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["check", "cloud", "database", "storage", "cache", "messages", "search", "ml", "graphql"], default="check")
    parser.add_argument("--check-interval", type=int, default=30, help="Legacy option; no polling is performed")
    args = parser.parse_args(argv)
    if args.mode != "check":
        print(json.dumps({"status": "BLOCKED", "reason": "no verified execution adapter", "external_actions_enabled": False}))
        return 2
    report = evaluate()
    print(json.dumps(report, sort_keys=True))
    return 0 if report["rhns_preflight_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
