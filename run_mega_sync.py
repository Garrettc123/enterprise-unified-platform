#!/usr/bin/env python3
"""UEEP entrypoint: real read-only preflight; unsupported sync modes fail closed."""
from ueep_preflight import main

if __name__ == "__main__":
    raise SystemExit(main())
