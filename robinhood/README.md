# Robinhood Chain Testnet QA Module

Automated testing suite for Robinhood Chain Testnet (`Chain ID: 46630`).

## Features
- **Synthra DEX & Liquidity:** Universal Router (`execute` + `Permit2`) swaps and V3 full-range liquidity provisioning.
- **Synthetic Stock Tokens:** Automated transfers, approvals, and balance checks for `TSLA`, `AMZN`, `PLTR`, `NFLX`, and `AMD`.
- **Contract Deployment:** Automated deployment and interaction with `HelloRobinhood`, custom `ERC-20`, and `ERC-721` (on-chain SVG) contracts.
- **Balance Scanner:** Multi-threaded CLI checker (`check_balances.py`) with CSV export.

## Usage
