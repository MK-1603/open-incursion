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

- **Canonical Repository (`MK-1603/open-incursion`):** Maintain an offline/mirror clone (`git clone --mirror`) covering both `main` and `temp` on encrypted storage. Never store backup credentials inside the repository.
- **Release Tag Preservation:** Fetch and back up tags regularly (`git fetch --tags --prune`). Never delete published release tags.
- **Credential Recovery:** If any GitHub token or credential is compromised or lost, immediately revoke it in GitHub Settings and generate a new narrowly scoped credential.
- **Workflow & Repository Restoration:** Re-apply `.github/workflows/` and repository rulesets from the verified local/mirror backup, then re-run CI and Security workflows to confirm green status.
