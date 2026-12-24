# AI-Native IT Operations Platform v3.0

An AI-assisted corporate IT operations platform designed to centralize identity administration, employee lifecycle automation, endpoint security, SaaS cost optimization and administrative governance.

Built as a hands-on enterprise IT portfolio project demonstrating how intelligent automation can improve security, operational efficiency and employee experience.

## Executive Dashboard

![Executive Dashboard](screenshots/executive-overview.png)

### Demonstration Results

| Operational Metric | Result |
|---|---:|
| Fictional employee records | 40 |
| Active employees | 37 |
| Managed endpoints | 40 |
| Assigned SaaS licenses | 199 |
| Office locations | 2 |
| Critical security findings | 5 |
| Potential annual SaaS savings | $4,944 |
| Automated tests passed | 317 |

All operational metrics are generated from simulated enterprise data. Potential savings do not represent realized financial results.

## Core Capabilities

### Identity and Access Management

- Simulated Google Workspace administration
- User provisioning and account suspension
- Department-based group membership
- Least-privilege shared drive permissions
- MFA compliance monitoring
- Identity risk detection

### Employee Lifecycle Automation

- HR-style onboarding and offboarding events
- Simulated SCIM-inspired provisioning workflows
- Session revocation simulation
- Access removal and license reclamation tracking
- Persistent lifecycle audit evidence

### Endpoint Management

![Endpoint Management](screenshots/endpoint-management.png)

- Simulated Jamf and Microsoft Intune administration
- macOS and Windows device inventory
- FileVault and BitLocker compliance monitoring
- EDR and patch compliance assessment
- Approval-controlled remote lock and wipe simulation
- Terminated employee asset recovery tracking

### SaaS Management and Cost Optimization

![SaaS Management](screenshots/saas-management.png)

- Centralized software license inventory
- Application usage and inactivity analysis
- Department and office-level expenditure reporting
- License reclamation recommendations
- Account and license reconciliation
- Duplicate financial reporting prevention through a designated inventory source

### AI Operations Copilot

![AI Copilot](screenshots/ai-copilot.png)

Powered by a locally hosted Qwen 2.5 model through Ollama.

- Context-aware operational analysis
- Prioritized security recommendations
- Executive briefing generation
- Identifier minimization
- Deterministic fallback when the local model is unavailable
- Advisory-only execution model

The AI copilot has no administrative execution capabilities.

### Governance and Compliance

![Governance and Compliance](screenshots/governance-compliance.png)

- Independent administrative approval workflow
- Simulated separation of duties
- Controlled execution gateway
- Duplicate execution prevention
- Persistent administrative audit logs
- Internal security control assessments
- JSON and CSV evidence reporting

## System Architecture

```mermaid
flowchart TD
    A[Streamlit Operations Center] --> B[Identity Administration]
    A --> C[Employee Lifecycle]
    A --> D[Endpoint Management]
    A --> E[SaaS Management]
    A --> F[Governance and Compliance]

    B --> G[(SQLite)]
    C --> G
    D --> G
    E --> G
    F --> G

    G --> H[Rule-Based Operations Advisor]
    H --> I[Identifier-Minimized Context]
    I --> J[Local Ollama AI Copilot]
    J --> K[Human Review]

    F --> L[Independent Approval]
    L --> M[Controlled Execution Gateway]
    M --> B
    M --> D
    M --> E
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic and automation |
| Streamlit | Centralized operations dashboard |
| SQLite | Persistent operational storage |
| Ollama | Local AI inference |
| Qwen 2.5 3B | Generative AI analysis |
| Pytest | Automated verification |
| GitHub Actions | Continuous integration |
| Pandas | Operational reporting |

## Getting Started

Clone the repository:

```bash
git clone https://github.com/Bharath3636/ai-native-it-operations.git
cd ai-native-it-operations
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Populate a fresh local database with fictional enterprise records:

```bash
python seed_demo.py
```

Launch the dashboard:

```bash
python -m streamlit run app.py
```

### Optional Local AI Setup

Install Ollama and download the model:

```bash
ollama pull qwen2.5:3b
```

The platform provides deterministic operational recommendations when the local AI model is unavailable.

## Automated Testing

```bash
python -m pytest -q
```

Verified development milestone:

```text
317 passed
```

Testing covers identity administration, lifecycle automation, endpoint management, SaaS optimization, approval governance, execution safeguards, AI context generation and compliance reporting.

## Security and Design Principles

- Human review before sensitive administrative changes
- Least-privilege access recommendations
- Independent approval for governed actions
- Transactional recording of selected administrative operations
- Read-only AI advisory capabilities
- Identifier minimization in AI context
- Explicit separation between simulated and production operations

## Project Limitations

This platform is a portfolio proof of concept, not a production IT administration system.

- Google Workspace, Jamf, Intune and SCIM integrations are simulated.
- Administrative identities are not authenticated through production RBAC.
- Direct backend functions are not universally restricted by the approval gateway.
- Audit records are persistent but not tamper-resistant.
- Multi-system workflows require additional production reconciliation safeguards.
- Financial figures are based on fictional software pricing.
- Compliance assessments do not establish SOC 2 certification.

## Author

**Bharath Reddy Musirika**

Enterprise IT Support | Cloud Infrastructure | Identity and Endpoint Management | IT Automation

Built to demonstrate practical corporate IT engineering, responsible AI adoption and operational ownership.