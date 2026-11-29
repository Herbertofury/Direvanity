# Direvanity development contract

## Reviewed portfolio pillars

Use Athena’s [Portfolio Pillars](https://github.com/Herbertofury/Athena/blob/main/guidance/PORTFOLIO_PILLARS.md) to route the current task. The [common invariants](https://github.com/Herbertofury/Athena/blob/main/guidance/PRODUCT_INVARIANTS.md), all five independent experience checks (Usability, Usefulness, Interactability, Helpfulness, Instant Access), and relevant domain rules apply; keep this repo’s existing policies and pinned snapshots. Read only affected standards at task start and verify the real affected path at closeout, not on every command.

**Local proof:** Game/Rust engine: keep strong combat/progression and variation, preserve saves and prove game-loop performance and optional modules.

Read README.md and docs/VISION.md, then the code for the affected subsystem.
The canonical source repository is https://github.com/Herbertofury/Dreadmarch.

- Preserve the ambition: a massive, character-led single-player action RPG and a reusable Rust engine.
- The user's 25 November direction supersedes RTS-first positioning. Character creation, class selection,
  exploration, towns, quests, loot and a full authored campaign are primary. Preserve the existing
  skirmish as an optional engine test; it must not substitute for the RPG.
- Diablo's full series, Lost Ark, original Divine Divinity (2002), the Divinity series, Path of Exile,
  and Path of Exile II are creative inspirations. Preserve each Diablo class identity in the roster.
- Research coverage must distinguish verified source abilities, original adaptations, implemented
  effects and future content; never label a representative ability sample as the complete inventory.
- Keep generic engine systems in dread-core, game rules in dread-sim, and rendering/input in clients.
- All clients must use the same authoritative Rust simulation. No JavaScript gameplay fork.
- Integer deterministic simulation, stable command ordering, explicit save/replay versions.
- Never claim an aspiration, benchmark target, compiled binary, or screenshot is a shipped AAAA feature.
- Never cap unit counts, omit content, or silently change simulation behavior to improve benchmark numbers.
- Use current compatible dependencies, pin the toolchain, retain Cargo.lock, and record upgrade evidence.
- Adopt upstream code only with exact provenance and its notices; third-party assets have separate provenance.
- Do not use image generation unless the current request explicitly authorizes it.
- Verify changes with the cheapest decisive tests, then exercise actual gameplay and a release build.
- Update docs/STATUS.md with verified results, remaining work, exact commit, and the next actionable milestone.
- Preserve unrelated user work. Checkpoint before long gates. Do not repeat a failed route unchanged.

Main gates: cargo fmt --all -- --check; cargo test --workspace --exclude dreadmarch-client;
cargo clippy --workspace --all-targets -- -D warnings; cargo build -p dreadmarch-client;
python3 scripts/build_web.py; cargo run -p dread-headless -- --verify.

<!-- BEGIN OWNER STORAGE GOVERNANCE v1 -->
## Mandatory development storage governance and task closeout (owner policy v1)

Applies to every repository, task, agent, sub-agent, local/remote worker and CI job. Keep existing project-specific and release rules; this policy governs development storage, not application runtime data or authorized deployment. Canonical policy: https://github.com/Herbertofury/Athena/blob/main/AGENTS.md#mandatory-development-storage-governance-and-task-closeout-owner-policy-v1

### Two-root rule — prevent waste before creating it
- Use exactly ONE configured canonical local development root per project and, when recovery storage is necessary, ONE configured local backup root (e.g. Project-Dev and Project-Backup). Reuse the existing owner-approved paths and equivalent remote workspace; never assume a drive letter or relocate an existing project. Before creating anything, discover and reuse the existing location and resources.
- Keep project source, necessary registered Git worktrees, build outputs and bounded task scratch in organized, approved locations within the development root. Normal source subdirectories are fine; prohibit additional development/backup roots, nested full repository copies, timestamped backup trees, recursive backups, duplicate environments and scattered temporary/build directories. Explicitly configured shared caches, installation/deployment targets and independent off-device disaster recovery are separate resources, not extra development roots.
- Use Git commits, branches, tags and shared-object worktrees instead of full clones or manual source copies. Register task/agent ownership and leases; coordinate workers and preserve uncommitted changes, stashes, unpublished commits, unique assets and active builds. Never force-remove dirty/active worktrees or rewrite published history without explicit authorization.
- Centralize compatible bounded package/compiler caches and immutable assets; isolate mutable outputs when concurrency requires it. Use lockfiles, pinned toolchains, reproducible builds, accurate ignore/exclusion rules and cache/artifact retention. Do not back up regenerable junk unless necessary for reliable reconstruction; prove regeneration before removing the last usable copy.

### Verified recovery and efficient tooling
- Maintain one logical local encrypted, incremental, deduplicated, lossless recovery repository per project when needed. Preserve unique data and independent off-device recovery for irreplaceable data. Verify integrity, metadata fidelity and actual restoration before deleting anything that depends on a backup. Use bounded, configurable retention; no backups of backups or redundant competing local archives. Do not prune the last usable recovery point.
- Use Rustic as the owner-selected default recovery backend. Test the actual current CLI and backup/check/restore workflow; diagnose and repair encountered defects instead of rejecting it solely for an experimental label. Keep Restic as an explicit optional comparator/fallback; benchmark Kopia and ZPAQFranz when relevant. Never switch backends or migrate a repository silently. Use adaptive compression; maximum compression for cold data only when worthwhile. Compare ratio, speed, RAM, scratch space and lossless restoration. Use configured CLI adapters for Worktrunk, Agentdisk/Kondo audit, Czkawka/Dust, Git-Sizer and compatible Cargo/sccache/pnpm/uv caches. Agentdisk/Kondo classifications do not authorize deletion. Verify current interfaces, licensing and actual results; do not claim a tool is faster without measurements. See https://github.com/Herbertofury/Athena/tree/main/crates/storageguard for the implementation and tested command coverage.
- Shared production storage tooling is Rust-first, CLI-first, portable, responsive and event-driven; use StorageGuard (Athena shared engine, Project Constellation orchestration) when available, not ad hoc Python/PowerShell deletion scripts. If unavailable, prioritize read-only audit and a minimal safe Rust implementation; do not delay the primary development task. Enforce with editable local machine-readable policy, budgets, retention, lifecycle hooks and CI checks where supported; never claim these controls exist or passed without verification.

### Configurable protection and cleanup
- Never hardcode drive letters, protected installations or personal paths into the engine. Support editable GUI/CLI exclusions, managed roots, protected paths and deployment targets, with operation-specific permissions. Cleanup protection does not block otherwise authorized development, updates, deployment or testing. Removing an exclusion does not authorize deletion. Store machine-specific paths locally, not in shared source.
- Automatically clean only verified disposable task-owned resources no longer in use, when execution permissions allow. For existing or uncertain data, audit first; present ONE consolidated exact selectable cleanup manifest (paths, ownership, reasons, allocated/reclaimable bytes, recovery evidence) and obtain genuine user approval for the selected batch. Revalidate filesystem identities, policy, changes and active leases immediately before deletion. Skip anything changed, locked, active, ambiguous or protected. Do not traverse symlinks, junctions, mount points or reparse points during deletion; account for hardlinks and do not overstate reclaimed bytes. Never bypass platform permissions. If local deletion is restricted, provide the user a portable Rust executable and manifest for direct review and operation. No redundant per-file application confirmations after valid batch approval.

### Mandatory task start and closeout gate
- At task start: resolve canonical roots, verify protections and active workers, reuse existing environments, and check storage budgets. Do not create new roots or redundant artifacts. Delegate substantial auditing independently when available without interrupting the original task.
- Before completion: preserve and verify the intended work; run applicable tests and existing release/publish gates; commit/publish when authorized and applicable; clean verified task-owned scratch and integrated worktrees; audit retained builds, caches and backups; verify recoverability where relevant. Confirm protected resources and authorized deployment targets remain intact except for intended changes. Report before/after allocated usage and actual reclaimed space when measured, retained items and reasons, skipped items, recovery/test evidence and unresolved blockers. Never claim cleanup, restore, CI, deployment or publication succeeded without evidence. Unapproved destructive cleanup remains pending, not a reason to discard completed development.
- Every agent and sub-agent must inherit these rules. Maintain this owner policy across existing and future repositories, preserve unrelated instructions, and do not weaken or silently omit it. Use https://github.com/Herbertofury/Athena and https://github.com/Herbertofury/Project-Constellation for shared implementation rather than duplicate incompatible engines.
<!-- END OWNER STORAGE GOVERNANCE v1 -->
