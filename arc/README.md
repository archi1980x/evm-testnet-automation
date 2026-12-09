# Arc Testnet QA & Scraper Module

Automated testing suite for Circle L1 Arc Testnet (`Chain ID: 5042002`), utilizing USDC as the native gas token.

## Features
- **Stablecoin & DEX Operations:** Automated `USDC`/`EURC` transfers, approvals, delegated `transferFrom` via helper contracts, and swaps via Arc StableFX & Synthra V3.
- **Smart Contract Deployment:** Automated deployment and state testing for `HelloArc`, `ArcVault` (deposit/withdraw/stake/unstake), custom `ERC-20`, and `ERC-721` contracts.
- **Address Scraper (`arc_scraper.py`):** Multi-source EOA address collector via Arcscan API and direct RPC block scanning.

## Usage
