# TERMINATOR
## State Acquisition, Ownership, and Deployment Architecture

**Document ID:** TERM-ARCH-ACQ-001  
**Version:** 0.1  
**Status:** APPROVED — OWNER REVIEW  
**Project:** Operation TERMINATOR / Operation Digital Buddy  
**Intended Acquiring Organization:** State of Alaska — Division of Public Assistance (DPA)

---

## 1. Purpose

This document establishes the architectural direction for making TERMINATOR discoverable, procurable, transferable, and ultimately ownable by the State of Alaska.

The objective is to develop TERMINATOR as a system that the State can independently acquire, operate, maintain, modify, upgrade, downgrade, integrate, and retire.

TERMINATOR is not intended to remain permanently dependent on its original developers or an outside hosting arrangement.

## 2. Intended Ownership

The intended final owner and operating authority is the State of Alaska, through the appropriate authorized State organization.

The acquisition process must establish the State's rights and practical ability to take control of the complete system.

Following authorized acquisition and acceptance:

- TERMINATOR becomes a State-owned system.
- The State controls its authorized operating environment.
- The State determines how and where it is deployed.
- The State may maintain, modify, upgrade, downgrade, integrate, or replace components.
- The State may authorize its own personnel or delegated agents to administer and operate it.
- The State may eventually discontinue or retire the system.

Ownership and operational authority must be established through appropriate acquisition, licensing, and acceptance arrangements.

## 3. Mission Preservation

Transfer of ownership does not change TERMINATOR's foundational mission.

**Foundational principle:**

"We don't make the rules. We fix the code so that the machines follow the rules. Period."

TERMINATOR's initial mission is to help identify, analyze, test, and correct defects in government benefits software, initially focusing on Alaska DPA Medicaid eligibility software and applicable SSI protections.

TERMINATOR must:

- Work from applicable law, regulations, approved policy, and authoritative requirements.
- Identify defects in software implementation.
- Develop and test proposed corrections.
- Verify that corrected software behaves according to governing requirements.
- Maintain evidence of findings, changes, testing, and approvals.

TERMINATOR must not independently invent eligibility rules, change public policy, manipulate individual beneficiary cases, or operate outside its authorized scope.

## 4. State Control and Administrative Independence

The acquired system must not require continued permission from its original developers to perform ordinary State-authorized operations.

The State must be able to:

- Access the source code and necessary build materials, subject to finalized acquisition rights.
- Build and deploy the system in an authorized environment.
- Configure and maintain its operating infrastructure.
- Manage authorized human and AI identities.
- Control credentials, keys, permissions, and administrative functions.
- Review and modify software under its own change-control procedures.
- Replace infrastructure or software components when appropriate.
- Conduct independent security and operational reviews.

The system must include sufficient technical and administrative documentation to support independent State operation.

## 5. Acquisition and Handover Requirements

The eventual acquisition arrangement should address:

1. Source-code ownership or perpetual rights sufficient for State maintenance and modification.
2. Software licensing and third-party dependencies.
3. Build instructions, dependency inventories, and reproducible build procedures.
4. Deployment and configuration documentation.
5. Administrative procedures and authorized access transfer.
6. Cryptographic key ownership, generation, rotation, and custody.
7. Data ownership, handling, retention, and destruction.
8. Security documentation and known limitations.
9. Test suites, acceptance criteria, and verification evidence.
10. Maintenance, upgrade, support, and transition arrangements.

The precise legal and contractual structure remains to be determined through appropriate State procurement and legal review.

## 6. Deployment Independence

TERMINATOR should be designed to support deployment in infrastructure authorized by the acquiring organization.

The architecture should avoid unnecessary dependence on a single hosting provider, external developer account, or proprietary deployment environment.

Potential deployment environments may include:

- State-managed infrastructure.
- State-authorized cloud infrastructure.
- Isolated development and testing environments.
- Other environments expressly approved by the State.

These are architectural considerations, not approved hosting selections.

## 7. Security and Governance

State ownership does not eliminate the system's security and authorization requirements.

The acquired system must preserve its approved security architecture, including:

- Principal-neutral human and AI identity.
- Explicit authority grants and bounded delegation.
- Separate approval and execution authority.
- Independent authorization enforcement.
- Workspace authorization and inherited baseline permissions.
- Auditable administrative and operational activity.
- Revocation and emergency controls.
- Default-deny behavior and fail-closed enforcement.

Changes to these controls must follow the State's authorized governance and change-management procedures.

The State's ability to modify the system does not mean that any individual employee or AI agent automatically has authority to make or deploy those modifications.

## 8. Acquisition and Acceptance

Before operational acceptance, the State should be able to evaluate:

- Whether the delivered system matches the approved requirements.
- Whether the State has the required ownership and modification rights.
- Whether the system can be built and deployed independently.
- Whether its security controls operate as documented.
- Whether its tests and verification evidence are reproducible.
- Whether administrative control and required credentials have been transferred appropriately.
- Whether known risks and limitations have been disclosed.

Acceptance criteria and the authorized accepting officials must be established through the State's procurement and governance processes.

## 9. Relationship to Other Architecture Documents

This document addresses acquisition, ownership, deployment, and operational independence.

It is separate from:

- **TARS-003 v0.3:** Authorization Authority implementation plan.
- **TERM-ARCH-AUTH-001 v0.2:** Authorization, delegation, and dynamic agent governance architecture.
- **TARS-003-AMENDMENT-AUTH-001 v0.1:** AI authority and delegation amendment.
- **TARS-003-AMENDMENT-WORKSPACE-001 v0.1:** Workspace authorization and minimum permission inheritance.

This document does not supersede those documents, authorize code changes, or authorize Stage 4 integration.

## 10. Decisions Still Required

The following matters remain open for future review:

- Public discovery and publication strategy.
- Source-code repository and release management.
- Licensing and intellectual-property arrangements.
- Third-party software and model licensing.
- Hosting and demonstration strategy.
- Procurement vehicle and acquisition pathway.
- Data and infrastructure transition procedures.
- Maintenance and support obligations.
- Final acceptance and transfer-of-control procedures.

No specific option in these areas is approved merely by inclusion in this draft.

## 11. Governing Principle

TERMINATOR is being developed with the intention that the State of Alaska can ultimately acquire it, own it, operate it, and control its future.

The system must be designed for that destination from the beginning.

Its mission, authorization safeguards, and governing requirements must remain explicit, documented, testable, and subject to authorized change control.

**End of Document — Version 0.1**