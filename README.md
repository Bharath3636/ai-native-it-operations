# Intelligent IT Operations

![Version](https://img.shields.io/badge/Version-2.0.0-blue)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red)
![Database](https://img.shields.io/badge/Database-SQLite-blue)
![Tests](https://img.shields.io/badge/Tests-27%20Passed-brightgreen)
![CI](https://github.com/Bharath3636/ai-native-it-operations/actions/workflows/ci.yml/badge.svg)

An IT service delivery and workflow automation prototype designed
to demonstrate how growing technology companies can improve
internal IT operations through structured request intake,
automated triage, employee lifecycle management, controlled
remediation, and operational visibility.

## Why I Built This

Working in enterprise IT support has shown me that many
operational challenges are not caused by technical complexity,
but by repetitive manual processes, fragmented workflows,
and inconsistent execution.

I wanted to explore how an internal IT function could scale
without increasing operational overhead at the same rate.

This project treats internal IT as an engineering discipline,
where recurring support activities become opportunities
for reusable automation, measurable service delivery,
and better employee experiences.

Version 2.0 extends the original incident triage prototype
into an integrated IT service management platform.

## Key Capabilities

- Employee self-service request portal
- Automated rule-based incident classification
- Priority assignment and troubleshooting recommendations
- Persistent ITSM ticket queue
- Engineer assignment and ticket status management
- SLA monitoring and breach escalation
- Approval-controlled simulated remediation
- Centralized SaaS account administration
- Department-based employee onboarding
- Comprehensive simulated account offboarding
- Duplicate provisioning prevention
- Persistent operational audit logs
- Interactive operational dashboards
- 27 automated tests
- GitHub Actions continuous integration

## Application Architecture

```mermaid
flowchart TD
    A[Employee Self-Service Portal] --> B[Classification Engine]
    B --> C[Priority and Recommendation]
    C --> D[(SQLite Database)]
    D --> E[IT Helpdesk Queue]

    E --> F[SLA Monitoring]
    F --> G[Overdue Ticket Escalation]
    E --> H[Engineer Assignment]
    E --> I{Human Approval}

    I -->|Approved| J[Simulated Remediation]
    I -->|Not Approved| K[Blocked Action]

    L[Employee Lifecycle Dashboard] --> M[Department Access Policies]
    M --> N[SaaS Automation Engine]

    O[SaaS Administration Dashboard] --> N

    N --> P{Approval Required}
    P -->|Approved| Q[Simulated Account Changes]
    P -->|Not Approved| R[Blocked Provisioning]

    J --> S[Persistent Audit Logs]
    K --> S
    G --> S
    Q --> S
    R --> S

    S --> D
    Q --> D
    D --> T[Operations Dashboard]
```

The application separates presentation, business logic,
data persistence, automation, and testing into reusable
Python modules.

## Application Modules

| Module | Responsibility |
|---|---|
| Operations Overview | Centralized operational visibility |
| Employee Portal | Employee request submission |
| IT Helpdesk | Ticket assignment, filtering, status management and remediation |
| SaaS Administration | Simulated application provisioning and deprovisioning |
| Employee Lifecycle | Department-based onboarding and offboarding |
| Audit Logs | Persistent ticket activity history |

## Incident Classification

The classification engine supports six operational domains.

| Category | Example |
|---|---|
| Identity & Access | Locked Okta account or MFA issue |
| Network | Wi-Fi, VPN or DNS failure |
| Endpoint | Laptop or device compliance issue |
| SaaS Applications | Google Workspace, Slack or software access |
| Employee Lifecycle | New hire onboarding or employee departure |
| Office Technology | Conference room AV or microphone failure |

Unknown requests are marked for manual investigation.

Classification currently uses deterministic keyword-based
rules rather than a trained AI model.

## SLA Management

| Priority | Demonstration Resolution Target |
|---|---|
| Critical | 1 hour |
| High | 4 hours |
| Medium | 8 hours |
| Low | 24 hours |
| Needs Review | 4 hours |

The SLA engine identifies requests as:

- Within SLA
- At Risk
- Breached
- Resolved
- Resolved Late

Overdue active tickets can be automatically escalated
when the helpdesk dashboard runs.

Repeated escalation of tickets already in the Escalated
state is prevented.

SLA policies are configurable demonstration assumptions,
not actual employer service commitments.

## SaaS Administration

The prototype simulates account provisioning and
deprovisioning across five enterprise applications:

- Google Workspace
- Slack
- Zoom
- Notion
- Okta

Administrative workflows require explicit approval.

The system maintains persistent account records and
prevents duplicate provisioning of active accounts.

Supported workflow outcomes include:

| Status | Meaning |
|---|---|
| Simulated Success | Account state updated |
| Blocked | Required approval was not provided |
| Skipped | Account already active or no active account exists |
| Failed | Invalid request or unsupported operation |

No live SaaS APIs are connected.

## Employee Lifecycle Automation

The lifecycle engine demonstrates centralized employee
onboarding and offboarding.

### Onboarding

- Select an employee identifier
- Select the employee's department
- Determine required applications
- Require explicit approval
- Execute simulated provisioning
- Record workflow results
- Display manual hardware and security checklist

### Department Access Policies

| Department | Applications |
|---|---|
| Engineering | Google Workspace, Slack, Notion, Okta |
| Sales | Google Workspace, Slack, Zoom, Okta |
| People & Operations | All five supported applications |
| IT | All five supported applications |

These policies are fictional examples.

### Offboarding

The offboarding workflow reviews all supported applications,
not only those assigned by the employee's department.

This demonstrates the importance of checking for access
outside the original onboarding policy.

Hardware recovery, session revocation, and resource ownership
review are presented as manual follow-up checklist items.

## Security and Human Oversight

The prototype incorporates several operational controls:

- Explicit approval before simulated administrative actions
- Default-deny behavior for supported remediation actions
- Duplicate account provisioning prevention
- Input and operation validation
- Parameterized SQL queries
- Persistent timestamped audit records
- Isolated databases for automated testing
- Local database files excluded from version control
- Read-only GitHub Actions repository permissions

These controls demonstrate secure workflow design concepts.

They do not replace authenticated authorization,
production access governance, or tamper-resistant audit systems.

## Persistent Data Storage

SQLite is used to maintain operational records across
application restarts.

The database contains the following application tables:

| Table | Purpose |
|---|---|
| tickets | Employee requests and SLA information |
| audit_logs | Ticket activity and remediation history |
| saas_accounts | Simulated employee application accounts |
| provisioning_logs | Provisioning and deprovisioning events |
| lifecycle_logs | Employee lifecycle workflow history |

The local database is generated automatically by the application
and is excluded from GitHub.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Application and automation logic |
| Streamlit | Interactive web interface |
| SQLite | Persistent operational data |
| Pytest | Automated testing |
| Git | Version control |
| GitHub Actions | Continuous integration |
| Mermaid | Architecture documentation |

## Project Structure

```text
ai-native-it-operations/
    .github/
        workflows/
            ci.yml
    app.py
    classifier.py
    remediation.py
    database.py
    employee_portal.py
    helpdesk.py
    saas_automation.py
    saas_dashboard.py
    lifecycle.py
    lifecycle_dashboard.py
    sla_engine.py
    test_operations.py
    test_v2.py
    requirements.txt
    .gitignore
    README.md
```

## Example End-to-End Workflow

1. An employee submits an identity-related support request.
2. The system categorizes the request and assigns a priority.
3. A persistent ticket and SLA deadline are created.
4. An IT engineer reviews and assigns the ticket.
5. Remediation without approval is blocked.
6. Approved simulated remediation is executed.
7. Both attempts are recorded in the audit history.
8. The engineer verifies the outcome and resolves the ticket.

## Testing and Validation

The application has been validated locally using Pytest.

| Metric | Observed Result |
|---|---|
| Automated tests | 27 |
| Passing tests | 27 |
| Failed tests | 0 |
| Local test pass rate | 100% |
| Observed execution time | 1.33 seconds |
| Incident categories | 6 |
| Supported SaaS applications | 5 |
| Department access policies | 4 |

Automated tests cover:

- Incident classification
- Unknown incident handling
- Ticket creation and assignment
- Ticket resolution
- Invalid status handling
- Persistent audit logging
- Unauthorized provisioning prevention
- Approved provisioning
- Duplicate provisioning prevention
- Account deprovisioning
- Department-based onboarding
- Employee offboarding
- SLA escalation
- Duplicate escalation prevention

Tests use isolated temporary databases to avoid modifying
local demonstration records.

GitHub Actions is configured to execute the complete
automated test suite on pushes and pull requests.

## Version Evolution

| Capability | Version 1.0 | Version 2.0 |
|---|---|---|
| Incident classification | Included | Expanded |
| Controlled remediation | Included | Ticket-integrated |
| Employee self-service | No | Included |
| Persistent database | No | SQLite |
| ITSM ticket management | No | Included |
| SLA monitoring | No | Included |
| SaaS administration | No | Included |
| Employee lifecycle management | No | Included |
| Audit logs | Session-based | Persistent |
| Automated tests | 9 | 27 |

## Engineering Challenges

### Git Repository Compatibility

The initial repository encountered a hash algorithm mismatch
between the local Git repository and the remote repository.

The local repository was reinitialized using a compatible
hash format after investigating the issue.

### CI Workflow Compatibility

The initial GitHub Actions checkout failed.

Updating the checkout action resolved the compatibility
issue in the original implementation.

### Persistent State Management

Version 2.0 replaces session-based audit storage with SQLite,
allowing operational records to persist across restarts.

### Controlled Workflow Execution

Provisioning, deprovisioning, and remediation workflows
incorporate explicit approval and duplicate action prevention
to demonstrate more consistent operational behavior.

## Getting Started

### Clone the Repository

```bash
git clone https://github.com/Bharath3636/ai-native-it-operations.git
cd ai-native-it-operations
```

### Create a Virtual Environment

```bash
python -m venv venv
```

Activate on Windows:

```cmd
venv\Scripts\activate
```

Activate on Linux or macOS:

```bash
source venv/bin/activate
```

### Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Launch the Application

```bash
python -m streamlit run app.py
```

Open:

http://localhost:8501

### Run Automated Tests

```bash
python -m pytest -v
```

### Run SLA Escalation Manually

```bash
python sla_engine.py
```

## Design Decisions and Limitations

This application is a portfolio proof of concept,
not a production ITSM platform.

- Classification uses deterministic rules, not an LLM.
- SaaS account changes and remediation are simulated.
- Approval controls are not tied to authenticated identities.
- Employee and administrator interfaces are not access-restricted.
- SLA escalation runs on helpdesk refresh or manual execution.
- Department policies and SLA targets are fictional examples.
- Hardware checklist items require manual execution.
- Multi-application lifecycle workflows are not atomic transactions.
- Audit records are persistent but not tamper-resistant.
- No real enterprise accounts or infrastructure are modified.

Only fictional employee information should be used
in the demonstration environment.

## Future Improvements

- LLM-assisted classification and knowledge recommendations
- Authenticated role-based access controls
- Okta and Google Workspace API integrations
- Enterprise ITSM platform integrations
- Background SLA monitoring
- Persistent hardware inventory management
- Centralized monitoring and observability
- Infrastructure deployment using Terraform

## Author

**Bharath Reddy Musirika**

Enterprise IT | IT Operations | Identity and Access Management |
Infrastructure Automation | Cloud Engineering

[GitHub Profile](https://github.com/Bharath3636)