# Recovery, Rollback, and Backup Guide

## 1. Controlled Rollback Procedure

Public `main` history is **never** rewritten or force-pushed.

1. Identify the problematic commit SHA on `main`.
2. Run the **Rollback** GitHub Actions workflow (`Actions` → `Rollback` → `Run workflow`) with:
   - `target_commit`: the commit SHA to revert
   - `reason`: short explanation of the rollback
3. The workflow creates a `rollback/revert-<sha>-<run>` branch and opens a Revert Pull Request targeting `main`.
4. Verify all CI and security checks pass on the Revert PR, then merge via squash/standard review.
5. Preserve all existing release tags; publish a patch release (`MAJOR.MINOR.PATCH+1`) if rolling back a tagged release.

## 2. Backup & Disaster Recovery

- **Public Repository (`MK-1603/open-incursion`):** Maintain an offline/mirror clone (`git clone --mirror`) on encrypted storage. Never store backup credentials inside either repository.
- **Private Repository (`MK-1603/open-incursion-private`):** Maintain an encrypted offline mirror backup of the `temp` branch and internal resources.
- **Release Tag Preservation:** Fetch and back up tags regularly (`git fetch --tags --prune`). Never delete published release tags.
- **Credential Recovery:** If `PUBLIC_REPO_TOKEN` or any GitHub credential is compromised or lost:
  1. Immediately revoke the compromised token in GitHub Settings.
  2. Generate a new narrowly scoped fine-grained PAT (or GitHub App credential) limited to `MK-1603/open-incursion` (`Contents: Read & Write`, `Pull Requests: Read & Write`).
  3. Update `PUBLIC_REPO_TOKEN` in `open-incursion-private` repository Actions secrets.
- **Workflow & Repository Restoration:** Re-apply `.github/workflows/` and repository rulesets from the verified local/mirror backup, then re-run CI and Security workflows to confirm green status.
