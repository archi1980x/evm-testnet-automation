#!/usr/bin/env python3
"""
Multi-wallet balance & synthetic stock token checker for Robinhood Chain Testnet
Usage:
  python check_balances.py
  python check_balances.py --min 0.001
  python check_balances.py --csv
"""

import argparse
import sys
import csv
import json
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from eth_account import Account
from web3 import Web3

RPC_URL  = "https://rpc.testnet.chain.robinhood.com"
EXPLORER = "https://explorer.testnet.chain.robinhood.com"

TOKENS = {
    "WETH": ("0x7943e237c7F95DA44E0301572D358911207852Fa", 18),
    "USDC": ("0xbf4479C07Dc6fdc6dAa764A0ccA06969e894275F", 6),
    "SYN":  ("0xC5124C846c6e6307986988dFb7e743327aA05F19", 18),
    "TSLA": ("0xC9f9c86933092BbbfFF3CCb4b105A4A94bf3Bd4E", 18),
    "AMZN": ("0x5884aD2f920c162CFBbACc88C9C51AA75eC09E02", 18),
    "PLTR": ("0x1FBE1a0e43594b3455993B5dE5Fd0A7A266298d0", 18),
    "NFLX": ("0x3b8262A63d25f0477c4DDE23F83cfe22Cb768C93", 18),
    "AMD":  ("0x71178BAc73cBeb415514eB542a8995b82669778d", 18),
}

# balanceOf(address) selector = keccak256("balanceOf(address)")[:4]
BALANCEOF_SELECTOR = "0x70a08231"

def load_lines(path):
    p = Path(path)
    if not p.exists():
        return []
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.strip().startswith("#")]

def rpc_call(method, params, proxy=None):
    """Простой JSON-RPC вызов через requests."""
    proxies = None
    if proxy:
        px = proxy if proxy.startswith("http") else f"http://{proxy}"
        proxies = {"http": px, "https": px}
    try:
        r = requests.post(
            RPC_URL,
            json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
            timeout=12,
            proxies=proxies,
            verify=False,
        )
        data = r.json()
        return data.get("result")
    except Exception:
        return None

def get_eth_balance(address, proxy=None):
    result = rpc_call("eth_getBalance", [address, "latest"], proxy)
    if result:
        return int(result, 16) / 10**18
    return None

def get_token_balance(address, token_addr, decimals, proxy=None):
    # Кодируем вызов balanceOf(address)
    padded = address[2:].lower().zfill(64)
    data   = BALANCEOF_SELECTOR + padded
    result = rpc_call("eth_call", [{"to": token_addr, "data": data}, "latest"], proxy)
    if result and result != "0x":
        return int(result, 16) / 10**decimals
    return 0.0

def get_wallet_balances(num, address, proxy):
    """Получает все балансы для одного кошелька."""
    out = {"num": num, "address": address}
    out["ETH"] = get_eth_balance(address, proxy)
    for sym, (addr, dec) in TOKENS.items():
        try:
            out[sym] = get_token_balance(address, addr, dec, proxy)
        except Exception:
            out[sym] = None
    return out

def fmt(v, dec=4):
    if v is None: return "ERR"
    if v == 0:    return "-"
    return f"{v:.{dec}f}"

def main():
    # Отключаем предупреждения requests
    import urllib3
    urllib3.disable_warnings()

    parser = argparse.ArgumentParser()
    parser.add_argument("--min",         type=float, default=0.0,  help="Мин ETH для показа")
    parser.add_argument("--csv",         action="store_true",      help="Сохранить CSV")
    parser.add_argument("--threads",     type=int,   default=10,   help="Потоков (по умолч. 10)")
    args = parser.parse_args()

    keys    = load_lines("data/private_keys.txt")
    proxies = load_lines("data/proxies.txt")

    if not keys:
        print("❌ data/private_keys.txt пуст!")
        sys.exit(1)

    wallets = []
    for i, key in enumerate(keys):
        pk   = key if key.startswith("0x") else f"0x{key}"
        addr = Account.from_key(pk).address
        prx  = proxies[i % len(proxies)] if proxies else None
        wallets.append((i + 1, addr, prx))

    print("=" * 105)
    print(f"ROBINHOOD CHAIN — БАЛАНСЫ КОШЕЛЬКОВ")
    print(f"Кошельков: {len(wallets)} | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 105)
    print(f"{'#':<5} {'Адрес':<44} {'ETH':>10} {'WETH':>8} {'USDC':>8} {'SYN':>8} {'TSLA':>7} {'AMZN':>7} {'PLTR':>7} {'NFLX':>7} {'AMD':>7}")
    print("-" * 105)

    # Запускаем параллельно через потоки
    results_map = {}
    with ThreadPoolExecutor(max_workers=args.threads) as ex:
        futures = {
            ex.submit(get_wallet_balances, num, addr, prx): num
            for num, addr, prx in wallets
        }
        done = 0
        for future in as_completed(futures):
            done += 1
            try:
                res = future.result()
                results_map[res["num"]] = res
            except Exception as e:
                num = futures[future]
                results_map[num] = {"num": num, "address": "?", "ETH": None}
            # Прогресс
            print(f"\r  Опрошено: {done}/{len(wallets)}...", end="", flush=True)

    print("\r" + " " * 40 + "\r", end="")  # очищаем строку прогресса

    # Выводим в порядке номеров
    total_eth  = 0.0
    active     = 0
    with_stock = 0
    csv_rows   = []

    for num in sorted(results_map.keys()):
        r = results_map[num]
        address = r.get("address", "?")
        eth  = r.get("ETH")  or 0.0
        weth = r.get("WETH") or 0.0
        usdc = r.get("USDC") or 0.0
        syn  = r.get("SYN")  or 0.0
        tsla = r.get("TSLA") or 0.0
        amzn = r.get("AMZN") or 0.0
        pltr = r.get("PLTR") or 0.0
        nflx = r.get("NFLX") or 0.0
        amd  = r.get("AMD")  or 0.0

        if isinstance(eth, float) and eth < args.min:
            continue

        total_eth += eth if isinstance(eth, float) else 0
        if isinstance(eth, float) and eth > 0:      active += 1
        if any([tsla, amzn, pltr, nflx, amd]):      with_stock += 1

        if   isinstance(eth, float) and eth >= 0.005: icon = "✅"
        elif isinstance(eth, float) and eth > 0:      icon = "⚠️ "
        else:                                          icon = "❌"

        print(
            f"{icon} #{num:<3} {address:<44}"
            f" {fmt(eth,5):>10}"
            f" {fmt(weth):>8}"
            f" {fmt(usdc,2):>8}"
            f" {fmt(syn,2):>8}"
            f" {fmt(tsla,2):>7}"
            f" {fmt(amzn,2):>7}"
            f" {fmt(pltr,2):>7}"
            f" {fmt(nflx,2):>7}"
            f" {fmt(amd,2):>7}"
        )

        if args.csv:
            csv_rows.append([num, address, eth, weth, usdc, syn, tsla, amzn, pltr, nflx, amd])

    print("-" * 105)
    print(f"\n📊 ИТОГО:")
    print(f"   Всего кошельков  : {len(wallets)}")
    print(f"   С ETH > 0        : {active}")
    print(f"   С Stock токенами : {with_stock}")
    print(f"   Суммарно ETH     : {total_eth:.4f} ETH")

    if args.csv:
        fname = f"balances_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(fname, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["#","address","ETH","WETH","USDC","SYN","TSLA","AMZN","PLTR","NFLX","AMD"])
            w.writerows(csv_rows)
        print(f"\n💾 Сохранено: {fname}")

    print(f"\n🔗 {EXPLORER}")

if __name__ == "__main__":
    main()
