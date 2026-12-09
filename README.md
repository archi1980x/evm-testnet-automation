# EVM Testnet Automation & QA Toolkit

Modular Python scripts for automated smart contract deployment, DEX interactions, and RPC stress-testing across EVM-compatible testnets.

## Supported Networks

### 1. Arc Testnet (Circle L1)
Automated workflow for testing native USDC gas mechanics, ERC-20/NFT contract deployments, and DEX liquidity operations on Arc Testnet.

* **Chain ID:** `5042002`
* **RPC Endpoint:** `https://arc.network`
* **Explorer:** [Arcscan Testnet](https://arcscan.app)

#### Key Modules
* **Token & Contract Interactions:** Automated `transfer`, `approve`, and `transferFrom` calls via helper contracts.
* **DEX & Liquidity Testing:** Swaps (`USDC/EURC`) via native Arc StableFX and Synthra V3 Universal Router, plus liquidity provisioning.
* **Smart Contract Deployment:** Automated deployment and state testing for custom `ERC-20`, `ERC-721` (NFT), and `HelloArc` contracts.
* **State & Recovery Tracking:** Local JSON state persistence (`arc_wallet_state.json`, `arc_stats.json`) for resuming interrupted test cycles.

---

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com
   cd evm-testnet-automation
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

Rename the `.example.txt` templates in the `arc/` directory before running:

1. **Private Keys:** Copy `private_keys.example.txt` to `private_keys.txt` and add test wallet keys (one per line).
2. **Target Addresses:** Copy `transfer_addresses.example.txt` to `transfer_addresses.txt` for transfer simulation.
3. **Proxies (Optional):** Copy `proxies.example.txt` to `proxies.txt` (`user:pass@host:port`).

## Usage

```bash
python arc/arc_bot.py
```

> **Disclaimer:** For testnet QA, RPC benchmarking, and educational purposes only.
