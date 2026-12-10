## :white_check_mark: Security gate `image`: PASSED

Commit `bd8059e` - policy: block on secrets, critical > 0, high > 0 (mode: enforce)

| Tool | Critical | High | Medium | Low | Note |
|------|---------:|-----:|-------:|----:|------|
| trivy-image | 0 | 0 | 102 | 86 | 47 HIGH without fix (accepted, tracked) |

<details><summary>trivy-image findings</summary>

- **HIGH** CVE-2026-76642 in `bsdutils` 1:2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78408 in `bsdutils` 1:2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78409 in `bsdutils` 1:2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78410 in `bsdutils` 1:2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-54369 in `libacl1` 2.3.2-2+b1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-76642 in `libblkid1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78408 in `libblkid1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78409 in `libblkid1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78410 in `libblkid1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-76642 in `liblastlog2-2` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78408 in `liblastlog2-2` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78409 in `liblastlog2-2` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78410 in `liblastlog2-2` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-76642 in `libmount1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78408 in `libmount1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78409 in `libmount1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78410 in `libmount1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2025-69720 in `libncursesw6` 6.5+20250216-2 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-76642 in `libsmartcols1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78408 in `libsmartcols1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78409 in `libsmartcols1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78410 in `libsmartcols1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-119373 in `libsqlite3-0` 3.46.1-7+deb13u2 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-119374 in `libsqlite3-0` 3.46.1-7+deb13u2 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-119379 in `libsqlite3-0` 3.46.1-7+deb13u2 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-16742 in `libsystemd0` 257.13-1~deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2025-69720 in `libtinfo6` 6.5+20250216-2 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-16742 in `libudev1` 257.13-1~deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-76642 in `libuuid1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78408 in `libuuid1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78409 in `libuuid1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78410 in `libuuid1` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-76642 in `login` 1:4.16.0-2+really2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78408 in `login` 1:4.16.0-2+really2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78409 in `login` 1:4.16.0-2+really2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78410 in `login` 1:4.16.0-2+really2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-76642 in `mount` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78408 in `mount` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78409 in `mount` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78410 in `mount` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2025-69720 in `ncurses-base` 6.5+20250216-2 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2025-69720 in `ncurses-bin` 6.5+20250216-2 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-9538 in `perl-base` 5.40.1-6+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-76642 in `util-linux` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78408 in `util-linux` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78409 in `util-linux` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))
- **HIGH** CVE-2026-78410 in `util-linux` 2.41.5-0+deb13u1 -> fix: none (webmail:bd8059ef6c495d8eb1c2447c4db0b1cd278b0cdd (debian 13.8))

</details>
