## :white_check_mark: Security gate `code`: PASSED

Commit `9a149ca` - policy: block on secrets, critical > 0, high > 0 (mode: enforce)

| Tool | Critical | High | Medium | Low | Note |
|------|---------:|-----:|-------:|----:|------|
| gitleaks | 0 | 0 | 0 | 0 | every secret is critical |
| semgrep | 0 | 0 | 0 | 0 |  |
| trivy-fs | 0 | 0 | 0 | 0 | 0 HIGH without fix (accepted, tracked) |

