# EVM Testnet Automation & QA Toolkit

Modular Python scripts for automated smart contract deployment, DEX interactions, and RPC stress-testing across EVM-compatible testnets.

## Modules

| Module | Network | Chain ID | Key Features |
| :--- | :--- | :--- | :--- |
| **[`arc/`](./arc)** | Arc Testnet (Circle L1) | `5042002` | Native USDC gas, StableFX & Synthra swaps, `ArcVault` dApp, EOA scraper |
| **[`robinhood/`](./robinhood)** | Robinhood Chain Testnet | `46630` | Synthra Universal Router (`Permit2`), Synthetic Stocks (`TSLA`, `AMZN`, etc.), CLI balance scanner |

---

## Quick Start

1. **Clone & install dependencies:**
   ```bash
   git clone https://github.com
   cd evm-testnet-automation
   pip install -r requirements.txt
   ```

2. **Configure environment files in the root directory:**
   * Copy `private_keys.example.txt` to `private_keys.txt` and add test wallet keys.
   * Copy `transfer_addresses.example.txt` to `transfer_addresses.txt` for transfer simulation.
   * Copy `proxies.example.txt` to `proxies.txt` (optional).

3. **Run any module:**
   ```bash
   python arc/arc_bot.py
   python robinhood/robinhood_bot.py
   ```

> **Disclaimer:** For testnet QA, RPC benchmarking, and educational purposes only.
