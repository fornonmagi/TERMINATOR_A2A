# TERMINATOR
## Architecture Decision Register

**Document ID:** TERM-ADR-001  
**Version:** 0.1  
**Status:** APPROVED — OWNER APPROVED  
**Project:** Operation TERMINATOR / Operation Digital Buddy  
**Last Updated:** November 18, 2026

---

## 1. Purpose

This register is the central record of architectural decisions governing TERMINATOR.

Its purpose is to preserve approved decisions, identify their governing documents, distinguish proposals from approved requirements, and track implementation status.

No proposal becomes an approved architectural requirement merely because it appears in this register.

## 2. Foundational Mission

**Decision ID:** TERM-DEC-001  
**Status:** APPROVED

Foundational motto:

"We don't make the rules. We fix the code so that the machines follow the rules. Period."

TERMINATOR's mission is to identify, analyze, test, and help correct defects in government benefits software so that software implements applicable legal and policy requirements correctly.

Initial focus: Alaska Division of Public Assistance Medicaid eligibility software, including applicable SSI protections.

TERMINATOR does not independently create public policy, manipulate individual beneficiary cases, or operate outside its authorized scope.

## 3. Authorization and Governance Decisions

### TERM-DEC-002 — Principal-Neutral Identity

**Status:** APPROVED  
**Governing document:** TERM-ARCH-AUTH-001 v0.2

Human and AI principals operate under the same foundational authorization framework. Each AI agent must have an individual identity and explicitly granted authority.

### TERM-DEC-003 — Approval and Execution Separation

**Status:** APPROVED  
**Governing document:** TERM-ARCH-AUTH-001 v0.2

Approval authority and execution authority are distinct. Approval does not automatically authorize execution.

### TERM-DEC-004 — Bounded Delegation

**Status:** APPROVED  
**Governing document:** TERM-ARCH-AUTH-001 v0.2

Authority must be explicitly delegated, bounded, attenuated, and auditable.

Maximum delegation depth: five levels, including the root principal.

No self-escalation or self-approval of authority expansion.

### TERM-DEC-005 — Independent Authorization Enforcement

**Status:** APPROVED  
**Governing document:** TARS-003 v0.2 and TERM-ARCH-AUTH-001 v0.2

Protected operations require independent authorization enforcement. Default decision is DENY. Indeterminate decisions fail closed.

### TERM-DEC-006 — Dynamic Agent Orchestration

**Status:** APPROVED  
**Governing document:** TERM-ARCH-AUTH-001 v0.2

The initial testing configuration may use a maximum of ten agents. The operational architecture must not impose a fixed maximum agent count.

Agent creation and scheduling must account for available resources, authorization, and security constraints.

Resource availability does not grant authority.

### TERM-DEC-007 — Workspace Authorization

**Status:** APPROVED — OWNER AUTHORIZED  
**Governing document:** TARS-003-AMENDMENT-WORKSPACE-001 v0.1

Authenticated and authorized workspace membership automatically provides the member with the workspace's defined baseline permissions.

Baseline permissions are minimum guaranteed permissions, not ceilings.

Additional authority requires an authorized grant or other valid authorization mechanism.

Directory access, discovery, file movement, or communication alone does not establish workspace membership or authorization.

Nested workspaces may inherit valid parent permissions and add authorized permissions or narrower restrictions, subject to governing authority.

Revocation of workspace membership removes inherited permissions.

## 4. State Acquisition and Ownership Decisions

### TERM-DEC-008 — Intended State Ownership

**Status:** APPROVED  
**Governing document:** TERM-ARCH-ACQ-001 v0.1

The intended acquiring and owning organization is the State of Alaska, through the appropriate authorized State organization, initially focused on DPA.

After authorized acquisition and acceptance, the State should control TERMINATOR's operation and future.

### TERM-DEC-009 — State Operational Independence

**Status:** APPROVED  
**Governing document:** TERM-ARCH-ACQ-001 v0.1

The State must be able to operate, maintain, modify, upgrade, downgrade, integrate, and retire TERMINATOR without permanent dependence on its original developers.

### TERM-DEC-010 — Acquisition Mechanisms Remain Open

**Status:** OPEN — FUTURE DECISION

The following have not yet been selected or approved:

- Public discovery and publication strategy.
- Source-code repository and release management.
- Licensing and intellectual-property arrangements.
- Third-party software and model licensing.
- Hosting and demonstration strategy.
- Procurement pathway.
- Data and infrastructure transition.
- Maintenance and support arrangements.
- Final acceptance and transfer-of-control procedures.

## 5. Implementation Plan Decisions

### TERM-DEC-011 — TARS-003 v0.3 Consolidated Plan

**Status:** APPROVED — OWNER APPROVED  
**Governing document:** TARS-003 Implementation Plan v0.3

The consolidated plan incorporates:

- TERM-ARCH-AUTH-001 v0.2.
- TARS-003-AMENDMENT-AUTH-001 v0.1.
- TARS-003-AMENDMENT-WORKSPACE-001 v0.1.

### TERM-DEC-012 — Stage 4 Integration Gate

**Status:** APPROVED  
**Governing document:** TARS-003 v0.2 and consolidated v0.3 plan

Stage 4 integration must not begin until all required Authorization Authority phases, security acceptance requirements, independent review, and integration design review are completed and the owner explicitly authorizes integration.

Approval of architecture documents does not authorize implementation or integration.

## 6. Implementation Status

| Component or deliverable | Current status |
|---|---|
| Existing crypto foundation | Implemented; tests previously passed |
| Existing unit-test baseline | 104 tests passed |
| Principal identity service | Not implemented |
| Authority registry | Not implemented |
| Delegation engine | Not implemented |
| Approval service | Not implemented |
| Policy decision engine | Not implemented |
| Execution enforcement | Not implemented |
| Workspace authorization | Approved design; not implemented |
| Dynamic orchestration integration | Approved design; not implemented |
| Audit and revocation integration | Not implemented |
| State acquisition architecture | Approved; saved locally |
| TARS-003 v0.3 | Approved; local save pending |

Implementation status must be updated only after inspection or testing provides evidence.

## 7. Approved Document Inventory

| Document | Version | Approval status | Local file status |
|---|---:|---|---|
| TARS-003 Implementation Plan | 0.2 | Historical approved baseline | Existing |
| TERM-ARCH-AUTH-001 | 0.2 | Approved | Local presence to verify |
| TARS-003-AMENDMENT-AUTH-001 | 0.1 | Approved | Local presence to verify |
| TARS-003-AMENDMENT-WORKSPACE-001 | 0.1 | Approved | Local presence to verify |
| TARS-003 Implementation Plan | 0.3 | Approved | Save pending |
| TERM-ARCH-ACQ-001 | 0.1 | Approved | Saved and structurally verified |
| TERM-ADR-001 | 0.1 | Approved | Saved; verification pending |

## 8. Change Control

All future architectural decisions must be recorded with:

1. Unique decision identifier.
2. Description of the decision.
3. Approval status.
4. Governing document.
5. Date of approval.
6. Implementation status.
7. Related decisions or dependencies.

Approved decisions must not be silently changed or overwritten.

Changes that materially alter approved architecture require explicit owner review and approval.

Historical document versions must be preserved.

## 9. Governing Principle

The Architecture Decision Register is the project's central decision-tracking record.

It must accurately distinguish what has been approved, what has merely been proposed, what has been implemented, and what has been independently verified.

**End of Document — Version 0.1**