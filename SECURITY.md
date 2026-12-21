# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| 4.x     | Yes       |
| < 4.0   | No        |

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.
Instead, report security issues privately via **GitHub Security Advisories** ("Report a vulnerability" in the repository's **Security** tab).

We aim to acknowledge reports within 48 hours and provide a fix or mitigation plan as quickly as possible.

## Security Practices

- The hosted site (`https://infinite-lang-code.web.app`) enforces **HSTS**, **`X-Content-Type-Options: nosniff`**, **`X-Frame-Options: DENY`**, **`Referrer-Policy`**, **`Cross-Origin-Opener-Policy`**, and strict **`Permissions-Policy`**.
- The live browser editor executes code inside a **sandboxed `iframe`** with zero server-side code execution.
- GitHub Actions workflows follow **least-privilege permissions** (`contents: read`).
- Never commit `.env` files, API keys, service account JSONs, or private keys to this repository.
