#!/usr/bin/env python3
"""
Arc Testnet -- address scraper v1.0

Criteria for REAL participants:
  EOA (not a smart contract)
  transactions_count >= 2 (at least 2-3 txns)
  Not a system address
  No duplicates

Arc note: gas is paid in USDC, no ETH balance to filter by.
Filter by transaction count only.

Usage:
  python arc_scraper.py               # 500 addresses
  python arc_scraper.py --count 200   # 200 addresses
  python arc_scraper.py --fast        # no tx filter, fast mode
  python arc_scraper.py --min-tx 5    # minimum 5 transactions
"""

import argparse
import os
import sys
import time
from datetime import datetime

import requests

# ══════════════════════════════════════════════════════════
# CONFIG
# ══════════════════════════════════════════════════════════

TARGET_COUNT = 500
ALL_FILE     = "arc_addresses_all.txt"
BATCH_FILE   = "arc_addresses_batch.txt"

RPC_URL  = "https://rpc.testnet.arc.network"
API_BASE = "https://testnet.arcscan.app/api/v2"

TIMEOUT   = 15
RPC_DELAY = 0.4
API_DELAY = 0.6

MIN_TX_COUNT = 2
MAX_USDC_BAL = 300.0  # max USDC balance -- excludes faucets/admins/whales

SYSTEM_ADDRESSES = {
    "0x0000000000000000000000000000000000000000",
    "0x000000000000000000000000000000000000dead",
    "0x0000000000000000000000000000000000000001",
    "0x0000000000000000000000000000000000000002",
    "0x0000000000000000000000000000000000000003",
    "0x0000000000000000000000000000000000000004",
    "0x3600000000000000000000000000000000000000",
    "0x89b50855aa3be2f677cd6303cec089b5f319d72a",
    "0x000000000022d473030f116ddee9f6b43ac78ba3",
    "0xca11bde05977b3631167028862be2a173976ca11",
    "0x4e59b44847b379578588920ca78fbf26c0b4956c",
    "0x867650f5eae8df91445971f14d89fd84f0c9a9f8",
}

# ══════════════════════════════════════════════════════════
# POOL
# ══════════════════════════════════════════════════════════

known = set()
if os.path.exists(ALL_FILE):
    with open(ALL_FILE) as f:
        for line in f:
            a = line.strip().lower()
            if a and not a.startswith("#"):
                known.add(a)

def ts():
    return datetime.now().strftime("%H:%M:%S")

def log(msg):
    print(f"[{ts()}] {msg}", flush=True)

# ══════════════════════════════════════════════════════════
# API
# ══════════════════════════════════════════════════════════

_s = requests.Session()
_s.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
})

def api_get(path, params=None):
    try:
        r = _s.get(f"{API_BASE}/{path}", params=params, timeout=TIMEOUT)
        if r.status_code == 429:
            log("  Rate limit -- waiting 30s...")
            time.sleep(30)
            return None
        if r.status_code >= 400:
            return None
        return r.json()
    except requests.exceptions.Timeout:
        log(f"  Timeout: {path}")
        return None
    except Exception as e:
        log(f"  Error: {e}")
        return None

# ══════════════════════════════════════════════════════════
# FILTER
# ══════════════════════════════════════════════════════════

def is_real_user(obj, fast=False):
    if not obj or not isinstance(obj, dict):
        return False
    al = (obj.get("hash") or "").lower()
    if not al or al in SYSTEM_ADDRESSES:
        return False
    if obj.get("is_contract", False):
        return False
    # Balance filter -- exclude faucets/admins with large USDC balances
    bal_raw = obj.get("coin_balance")
    if bal_raw is not None:
        try:
            bal_usdc = int(bal_raw) / 10**18
            if bal_usdc > MAX_USDC_BAL:
                return False  # faucet/admin/whale
        except (TypeError, ValueError):
            pass

    if fast:
        return True

    tx = obj.get("transactions_count")
    if tx is not None:
        try:
            if int(tx) < MIN_TX_COUNT:
                return False
        except (TypeError, ValueError):
            pass
    return True

# ══════════════════════════════════════════════════════════
# SOURCE 1: /addresses
# ══════════════════════════════════════════════════════════

def src_addresses(new_addrs, target, fast):
    log("--- Source 1: /addresses ---")
    next_p = None
    page   = 0
    no_new = 0

    while len(new_addrs) < target:
        page += 1
        params = dict(next_p) if next_p else {}
        print(f"  -> page {page}... ", end="", flush=True)

        data = api_get("addresses", params)
        if not data:
            print("API error")
            time.sleep(API_DELAY * 5)
            continue

        items  = data.get("items", [])
        next_p = data.get("next_page_params")
        added  = 0

        for item in items:
            if len(new_addrs) >= target:
                break
            al = (item.get("hash") or "").lower()
            if not al or al in known or al in new_addrs:
                continue
            if not is_real_user(item, fast):
                continue
            new_addrs.add(al)
            known.add(al)
            added += 1
            tx_c = item.get("transactions_count", "?")
            bal_raw = item.get("coin_balance")
            try:
                bal = int(bal_raw) / 10**18
                bal_s = f"{bal:.2f}USDC"
            except Exception:
                bal_s = "?USDC"
            print(f"\n    [+] {al}  tx={tx_c}  {bal_s}  | {len(new_addrs)}/{target}", flush=True)

        no_new = 0 if added > 0 else no_new + 1
        print(f"page {page}: {len(items)} addr -> +{added} | total {len(new_addrs)}/{target}", flush=True)

        if no_new >= 5:
            log("  5 pages without new -> switching to /transactions")
            break
        if next_p is None:
            log("  End of /addresses")
            break

        time.sleep(API_DELAY)

# ══════════════════════════════════════════════════════════
# SOURCE 2: /transactions
# ══════════════════════════════════════════════════════════

def src_transactions(new_addrs, target, fast):
    log("--- Source 2: /transactions ---")
    log(f"    Filter: EOA | tx >= {MIN_TX_COUNT}")

    next_p   = None
    page     = 0
    restarts = 0

    while len(new_addrs) < target:
        page += 1
        params = dict(next_p) if next_p else {}
        print(f"  -> page {page}... ", end="", flush=True)

        data = api_get("transactions", params)
        if not data:
            print("API error")
            time.sleep(API_DELAY * 5)
            continue

        items  = data.get("items", [])
        next_p = data.get("next_page_params")

        page_addrs = {}
        for tx in items:
            for field in ["from", "to"]:
                obj = tx.get(field)
                if not isinstance(obj, dict):
                    continue
                al = (obj.get("hash") or "").lower()
                if al and al not in page_addrs:
                    page_addrs[al] = obj

        added   = 0
        checked = 0

        for al, obj in page_addrs.items():
            if len(new_addrs) >= target:
                break
            if al in known or al in new_addrs or al in SYSTEM_ADDRESSES:
                continue
            if obj.get("is_contract", False):
                continue
            checked += 1

            if fast:
                new_addrs.add(al)
                known.add(al)
                added += 1
                print(f"\n    [+] {al}  | {len(new_addrs)}/{target}", flush=True)
            else:
                time.sleep(API_DELAY * 0.5)
                info = api_get(f"addresses/{al}")
                if info and is_real_user(info, fast=False):
                    new_addrs.add(al)
                    known.add(al)
                    added += 1
                    tx_c = info.get("transactions_count", "?")
                    bal_raw = info.get("coin_balance")
                    try:
                        bal = int(bal_raw) / 10**18
                        bal_s = f"{bal:.2f}USDC"
                    except Exception:
                        bal_s = "?USDC"
                    print(f"\n    [+] {al}  tx={tx_c}  {bal_s}  | {len(new_addrs)}/{target}", flush=True)

        print(
            f"page {page}: {len(items)} tx -> {len(page_addrs)} addr"
            f" -> checked {checked} -> +{added}"
            f" | total {len(new_addrs)}/{target}",
            flush=True
        )

        if next_p is None:
            restarts += 1
            if restarts > 3:
                log("  Done with /transactions")
                break
            log(f"  End of history, waiting 60s... ({restarts}/3)")
            time.sleep(60)
            next_p = None
            continue

        time.sleep(API_DELAY)

# ══════════════════════════════════════════════════════════
# SOURCE 3: RPC blocks
# ══════════════════════════════════════════════════════════

_rpc_id = 0

def rpc_call(method, params):
    global _rpc_id
    _rpc_id += 1
    try:
        r = requests.post(
            RPC_URL,
            json={"jsonrpc": "2.0", "id": _rpc_id, "method": method, "params": params},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        return r.json().get("result")
    except Exception:
        return None

def src_rpc(new_addrs, target, fast):
    log("--- Source 3: RPC (blocks) ---")
    res = rpc_call("eth_blockNumber", [])
    if not res:
        log("  RPC unavailable")
        return
    cur = int(res, 16)
    log(f"  Latest block: {cur}")

    while len(new_addrs) < target:
        block = rpc_call("eth_getBlockByNumber", [hex(cur), True])
        if not block:
            cur -= 1
            time.sleep(RPC_DELAY)
            continue

        txs   = block.get("transactions", [])
        added = 0

        for tx in txs:
            if len(new_addrs) >= target:
                break
            addr = tx.get("from", "")
            al   = addr.lower() if addr else ""
            if not al or al in known or al in new_addrs or al in SYSTEM_ADDRESSES:
                continue

            if fast:
                new_addrs.add(al)
                known.add(al)
                added += 1
                print(f"    [+] {al}  block={cur}  | {len(new_addrs)}/{target}", flush=True)
            else:
                time.sleep(RPC_DELAY)
                info = api_get(f"addresses/{al}")
                if info and is_real_user(info, fast=False):
                    new_addrs.add(al)
                    known.add(al)
                    added += 1
                    tx_c = info.get("transactions_count", "?")
                    print(f"    [+] {al}  tx={tx_c}  block={cur}  | {len(new_addrs)}/{target}", flush=True)

        if added > 0 or cur % 500 == 0:
            log(f"  block {cur}: {len(txs)} tx -> +{added} | {len(new_addrs)}/{target}")

        cur -= 1
        time.sleep(RPC_DELAY)

# ══════════════════════════════════════════════════════════
# SAVE
# ══════════════════════════════════════════════════════════

def save(new_addrs):
    with open(BATCH_FILE, "w") as f:
        f.write(f"# Arc Testnet addresses | {ts()} | count: {len(new_addrs)}\n")
        for a in sorted(new_addrs):
            f.write(a + "\n")

    with open(ALL_FILE, "a") as f:
        for a in sorted(new_addrs):
            f.write(a + "\n")

    log(f"Saved -> {BATCH_FILE}: {len(new_addrs)} addresses")
    log(f"Saved -> {ALL_FILE}: {len(known)} total")

# ══════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════

def main():
    global MIN_TX_COUNT, MAX_USDC_BAL

    parser = argparse.ArgumentParser(description="Arc Testnet Address Scraper v1.0")
    parser.add_argument("--count",    type=int,  default=TARGET_COUNT, help=f"How many to collect (default: {TARGET_COUNT})")
    parser.add_argument("--fast",     action="store_true", help="No tx filter, fast mode")
    parser.add_argument("--rpc-only", action="store_true", help="RPC only mode")
    parser.add_argument("--min-tx",   type=int,  default=MIN_TX_COUNT, help=f"Min tx count (default: {MIN_TX_COUNT})")
    parser.add_argument("--max-bal",  type=float, default=MAX_USDC_BAL, help=f"Max USDC balance (default: {MAX_USDC_BAL})")
    args = parser.parse_args()

    MIN_TX_COUNT = args.min_tx
    MAX_USDC_BAL = args.max_bal

    print("=" * 60)
    print("ARC TESTNET ADDRESS SCRAPER v1.0")
    print(f"Explorer: https://testnet.arcscan.app")
    print(f"Target: {args.count} addresses  |  Already known: {len(known)}")
    print(f"Filters:")
    print(f"  EOA only (no contracts)")
    if not args.fast:
        print(f"  transactions >= {MIN_TX_COUNT}")
        print(f"  USDC balance <= {MAX_USDC_BAL}")
    else:
        print(f"  FAST mode -- EOA only, no tx filter")
    print(f"Started: {ts()}")
    print("=" * 60)
    print()

    new_addrs = set()
    t0 = time.time()

    try:
        if args.rpc_only:
            src_rpc(new_addrs, args.count, args.fast)
        else:
            src_addresses(new_addrs, args.count, args.fast)
            if len(new_addrs) < args.count:
                log(f"Need {args.count - len(new_addrs)} more -> /transactions")
                src_transactions(new_addrs, args.count, args.fast)
            if len(new_addrs) < args.count:
                log(f"Need {args.count - len(new_addrs)} more -> RPC")
                src_rpc(new_addrs, args.count, args.fast)

    except KeyboardInterrupt:
        log(f"\nStopped. Collected: {len(new_addrs)}")

    elapsed = (time.time() - t0) / 60
    log(f"Time: {elapsed:.1f} min")

    if new_addrs:
        save(new_addrs)
        print()
        print("=" * 60)
        print(f"DONE: {len(new_addrs)} addresses collected")
        print(f"  -> copy {BATCH_FILE} to data/transfer_addresses.txt")
        print("=" * 60)
    else:
        print("\nNo addresses collected.")
        print("Try: python arc_scraper.py --fast")
        sys.exit(1)

if __name__ == "__main__":
    main()
