# Intelligent IT Operations

![Python](https://img.shields.io/badge/Python-3.13-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red)
![Tests](https://img.shields.io/badge/Tests-9%20Passed-brightgreen)
![CI](https://github.com/Bharath3636/ai-native-it-operations/actions/workflows/ci.yml/badge.svg)

A Python-based IT operations automation prototype that brings incident triage, troubleshooting recommendations, controlled remediation, and operational visibility into a single interface.

## Why I Built This

Having worked in enterprise IT support, I have seen how much time engineers spend investigating recurring authentication, endpoint, network, and application issues.

Many of these incidents follow predictable troubleshooting patterns. However, the processes are often manual, inconsistent, or dependent on individual engineers.

I wanted to explore a simple question:

**How much of the initial IT support workflow can be automated without removing human judgment from important operational decisions?**

This project is my first step toward answering that question.

I was also inspired by Cognition's approach to treating internal IT as an engineering function, where recurring operational problems become opportunities to build reusable tools and automation.

## What the Application Does

An employee describes an IT issue through a web interface. The application categorizes the incident, assigns a predefined priority, and recommends an appropriate troubleshooting workflow.

Before any simulated remediation can proceed, explicit human approval is required.

Every remediation attempt is recorded in the session audit log, providing visibility into approved, blocked, and escalated actions.

## Key Features

- Automated incident classification across five IT domains
- Rule-based incident priority assignment
- Standardized troubleshooting recommendations
- Human-in-the-loop remediation approval
- Default-deny remediation behavior
- Interactive operational dashboard
- Timestamped session audit logs
- Automated Python unit tests
- GitHub Actions continuous integration

## Architecture

```mermaid
flowchart TD
    A[Employee Support Ticket] --> B[Incident Classification]
    B --> C[Troubleshooting Recommendation]
    C --> D{Human Approval}
    D -->|Approved| E[Simulated Remediation]
    D -->|Not Approved| F[Block Remediation]
    E --> G[Audit Logs]
    F --> G
    G --> H[Operational Dashboard]
```

The application separates classification, remediation, and the user interface into individual Python modules so that each component can be maintained and tested independently.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Classification and remediation logic |
| Streamlit | Interactive web interface |
| Pytest | Automated unit testing |
| Git | Source control |
| GitHub Actions | Continuous integration |
| YAML | Workflow configuration |

## Supported Incident Categories

| Category | Example Incident | Recommended Action |
|---|---|---|
| Identity and Access | Locked Okta account or MFA failure | Verify account and authentication settings |
| Network | VPN, DNS, or Wi-Fi failure | Investigate connectivity and DNS configuration |
| Endpoint | Device compliance or patching issue | Review device health and compliance |
| SaaS Applications | Microsoft 365 or Slack access issue | Verify licensing and application access |
| Employee Lifecycle | Onboarding or offboarding request | Review provisioning and access permissions |

Incidents that cannot be classified are escalated for manual investigation rather than forcing an automated recommendation.

## Security and Human Oversight

One of my main priorities was ensuring that automation does not automatically translate into unrestricted access or execution.

The prototype includes the following controls:

- Remediation is denied by default.
- Explicit approval is required before simulated execution.
- Only predefined remediation categories are supported.
- Unknown incidents are escalated for manual review.
- Remediation attempts are recorded with timestamps.
- The CI workflow uses read-only repository permissions.

These controls demonstrate the importance of human oversight when introducing automation into enterprise IT operations.

They are prototype controls, not a replacement for production authentication, authorization, or access governance.

## Example Workflow

Consider an employee who submits the following incident:

"My Okta account is locked and I cannot access Microsoft 365."

The application produces:

| Field | Result |
|---|---|
| Category | Identity and Access |
| Priority | High |
| Recommendation | Verify account status and authentication settings |
| Approval required | Yes |
| Remediation without approval | Blocked |
| Remediation with approval | Simulated account recovery workflow |

The result is then reflected in the operational metrics and audit log.

## Project Structure

```text
ai-native-it-operations/
├── .github/
│   └── workflows/
│       └── ci.yml
├── app.py
├── classifier.py
├── remediation.py
├── test_operations.py
├── requirements.txt
├── .gitignore
└── README.md
```

| File | Responsibility |
|---|---|
| app.py | Dashboard and workflow orchestration |
| classifier.py | Incident classification and recommendations |
| remediation.py | Approval checks and simulated remediation |
| test_operations.py | Automated functional tests |
| ci.yml | Continuous integration workflow |
| requirements.txt | Python dependencies |

## Testing and Validation

I validated the core application logic locally using Pytest and configured GitHub Actions to automatically run tests whenever changes are pushed to the repository.

| Metric | Observed Result |
|---|---|
| Automated unit tests | 9 |
| Passing unit tests | 9/9 |
| Unit test pass rate | 100% |
| Supported incident categories | 5 |
| Dashboard remediation attempts | 2 |
| Approved simulated remediation | 1 |
| Blocked unapproved remediation | 1 |
| GitHub Actions pipeline | Successful |

The tests cover incident classification, unknown incident handling, approval enforcement, and simulated remediation behavior.

[View successful CI workflow](https://github.com/Bharath3636/ai-native-it-operations/actions/runs/47281021154)

## Engineering Challenges

### Git Repository Compatibility

During publishing, I encountered a hash algorithm mismatch between my local Git repository and the remote GitHub repository.

The local repository used SHA-1, while the remote repository advertised SHA-256.

I investigated the issue using Git protocol tracing, backed up the original repository metadata, and reinitialized the local repository using the compatible hash format.

### GitHub Actions Checkout Failure

The initial CI workflow failed during repository checkout.

I investigated the workflow logs, updated the checkout action, and successfully ran the corrected pipeline.

These issues provided a useful reminder that building an application is only part of the engineering process. Source control compatibility, dependency management, and reliable delivery workflows also matter.

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/Bharath3636/ai-native-it-operations.git
cd ai-native-it-operations
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment on Windows:

```cmd
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Launch the Application

```bash
python -m streamlit run app.py
```

Open the application in your browser:

http://localhost:8501

### 5. Run Automated Tests

```bash
python -m pytest -v
```

## Design Decisions and Limitations

I intentionally kept the initial implementation lightweight so that I could focus on the core operational workflow.

- Incident classification currently uses keyword-based rules rather than an AI model.
- Priorities are predefined and do not dynamically assess business impact.
- Remediation actions are simulated.
- Audit logs are stored in session memory.
- The approval mechanism does not implement production-grade authorization.
- No real enterprise accounts, devices, or infrastructure are modified.

The current implementation establishes a foundation for future AI-assisted IT workflows without introducing unnecessary infrastructure complexity.

## What I Would Build Next

My next priorities would be:

- Introduce LLM-assisted incident classification and recommendations.
- Integrate Okta and Microsoft Graph APIs.
- Implement persistent audit logging.
- Add role-based approval and authentication controls.
- Connect the application to enterprise ITSM platforms.
- Introduce proactive incident detection.
- Provision infrastructure using Terraform.

The long-term goal is to move from reactive IT support toward proactive, secure, and measurable IT engineering.

## Author

**Bharath Reddy Musirika**

Enterprise IT | Identity and Access Management | Infrastructure Automation | Cloud Engineering

[GitHub Profile](https://github.com/Bharath3636)
