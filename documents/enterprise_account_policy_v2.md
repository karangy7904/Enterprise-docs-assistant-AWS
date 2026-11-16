# Enterprise Account Access & Authentication Policy
**Document ID:** SEC-POL-2026-v2.2  
**Effective Date:** February 1, 2026  
**Status:** Active / Current Standard  
**Applicability:** Global Employees, Vendors, and Contractors  

---

### 1. Modern Passwordless Authentication and Credential Standards (Current 2026)
Policy Version 2.2 replaces legacy password rotation with Zero Trust Identity verification.
- **Passwordless Access:** All corporate systems utilize FIDO2/WebAuthn biometric passkeys (Touch ID, Windows Hello) and Okta FastPass.
- **Password Expiration Removed:** In alignment with modern NIST SP 800-63B standards, mandatory periodic password expiration (e.g. 90-day rotation) is eliminated because frequent rotations promote weaker memorized variations.
- **Adaptive Risk Engine:** Logins are dynamically evaluated using user risk signals (IP reputation, geographic velocity, and endpoint device posture).
- **MFA Security:** SMS OTP and hardware tokens are completely deprecated due to SIM-swapping vulnerability; phishing-resistant push notifications or hardware FIDO2 security keys are mandatory.

### 2. Remote Access: Zero Trust Network Access (ZTNA)
Legacy GlobalProtect VPN gateways have been decommissioned in favor of Cloudflare Zero Trust Network Access (ZTNA).
- **Continuous Session Policy:** Connections do not terminate on an arbitrary 8-hour timeout. Sessions remain continuously active as long as device compliance health checks (CrowdStrike Falcon agent status, disk encryption, OS patch level) remain valid.
- **BYOD Support:** Contractors and mobile employees may access approved browser-based SaaS apps from personal devices subject to isolated container isolation and browser DLP restrictions.

### 3. Automated Contractor Account Provisioning
Vendor and contractor onboarding is fully digitized:
- Access requests are initiated through the Jira Service Management Identity Portal with automated manager and departmental security sign-off.
- **Approval SLA:** Approvals are processed within 2 hours through automated identity lifecycle pipelines (SailPoint / Okta Workflows), replacing the legacy 14-day manual email review.
- **Just-In-Time (JIT) Privileges:** Contractor access is granted with granular time-bound scopes defaulting to the project milestone end date, with automated revocation upon project completion.
