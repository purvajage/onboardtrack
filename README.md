
# OnboardTrack – Employee Call Activity & Customer Onboarding Analytics

**A role-based application for managing employee calling activity, customer follow-ups and onboarding analytics.**

## 1. Overview

OnboardTrack is a Python-based application developed to address a workflow problem observed in a marketing team environment.

Marketing teams handle customer calls, follow-ups and onboarding activities. Keeping track of employee-wise calling activity, call outcomes, pending follow-ups and customer onboarding progress can become difficult when information is maintained across different records or files.

OnboardTrack provides a centralised interface to manage calling activity, monitor employee targets and analyse customer onboarding records separately.

The application is designed for two types of users:

- **Admin:** Manages employees, imports data, reviews analytics and assigns calling targets.
- **Employee:** Records customer calls, views personal activity and monitors assigned targets.

## 2. Problem Statement

The project focuses on the following workflow challenges:

- Maintaining and reviewing customer call records.
- Categorising call outcomes and customer responses.
- Identifying pending customer follow-ups.
- Monitoring employee-wise calling activity.
- Assigning and tracking employee-specific targets.
- Reviewing customer onboarding progress separately from calling activity.

The objective is to make these activities easier to organise and monitor through a focused application.

## 3. Key Features

### Admin Module

- Admin login and role-based access.
- Create and manage employee accounts.
- Import supported calling and onboarding data files.
- View calling analytics.
- View customer onboarding analytics separately.
- Assign employee-specific call targets.
- Set target deadlines.
- Monitor employee target progress.

### Employee Module

- Individual employee login.
- Record customer calling activity.
- View personal call history.
- Review calling outcomes.
- View assigned targets and deadlines.
- Monitor target progress.
- Receive in-application target assignment notifications.

### Calling Analytics

The calling analytics module focuses on employee calling activity.

It includes:

- Total calling records.
- New calls and follow-up activity.
- Situation-wise call distribution.
- Employee-wise call counts.
- Contact status analysis.
- Follow-up analysis.
- Daily calling trends.
- Employee performance comparison.
- Unclassified call remarks.

### Customer Onboarding Analytics

A separate analytics module focused on customer onboarding records.

It helps administrators review onboarding-related information without mixing it with employee calling activity.

### Call Remark Classification

The application uses rule-based classification with regular expressions to categorise call remarks.

Classification categories include:

- Customer not answering.
- Unable to connect.
- Line busy.
- Interested – Start Later.
- Not Interested.
- Funds Not Available.
- Already Started.
- Language Barrier.
- Unknown Remark.

Unclassified remarks can be reviewed and corrected manually.

## 4. Technology Stack

| Technology          | Usage                      |
| ------------------- | -------------------------- |
| Python              | Application logic          |
| Streamlit           | User interface             |
| SQLite              | Database                   |
| Pandas              | Data processing            |
| Plotly              | Data visualisation         |
| Pytest              | Automated testing          |
| Regular Expressions | Call remark classification |

## 5. Application Architecture

The application follows a modular structure.

```text
User
 |
 v
Streamlit Interface
 |
 v
Authentication & Role Management
 |
 +----------------------+
 |                      |
 v                      v
Admin Module        Employee Module
 |                      |
 +----------+-----------+
            |
            v
     Application Logic
            |
     +------+------+
     |             |
     v             v
Calling Analytics   Onboarding Analytics
     |             |
     +------+------+
            |
            v
       SQLite Database
```

### Main Application Components

- **UI Layer:** Streamlit pages and user interactions.
- **Authentication Layer:** Login, password verification and role-based access.
- **Application Layer:** Call logging, target management, imports and analytics.
- **Data Layer:** SQLite database operations and data processing.
- **Testing Layer:** Pytest-based verification of application functionality.

## 6. Project Structure

```text
OnboardTrack/
│
├── app.py
├── requirements.txt
├── README.md
│
├── src/
│   ├── ui/
│   ├── database/
│   ├── processors.py
│   ├── importers.py
│   └── call_classifier.py
│
├── tests/
│   ├── test_auth.py
│   ├── test_database.py
│   ├── test_importers.py
│   └── test_analytics.py
│
├── data/
│   └── data.csv
│
├── video/
│   └── Application demonstration video(s)
│
├── ai-chats/
│   └── README.md
│
├── research.md
├── fieldwork.md
└── reflection.md
```

*Note: The structure is illustrative. Refer to the actual repository for the complete file structure.*

## 7. Installation and Setup

### Prerequisites

- Python 3.10 or later (use the version supported by your dependencies).
- Git.
- pip.

### Step 1: Clone the repository

```bash
git clone YOUR_PUBLIC_GITHUB_REPOSITORY_URL
```

### Step 2: Navigate to the project directory

```bash
cd OnboardTrack
```

### Step 3: Create a virtual environment

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 4: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Run the application

```bash
streamlit run app.py
```

The application should open in your browser at the local Streamlit address displayed in the terminal.

## 8. Running Tests

The project uses Pytest for automated testing.

Install Pytest if it is not already included:

```bash
pip install pytest
```

Run the test suite:

```bash
pytest -v
```

Test results should be documented only after executing the tests in the final project environment.

## 9. Data Handling

OnboardTrack supports importing calling and onboarding information through supported file formats.

The project uses Pandas for data processing and SQLite for application storage.

Important data-handling considerations:

- Validate imported file formats and required columns.
- Handle missing or invalid values.
- Check for duplicate records.
- Avoid exposing customer personal information.
- Use authorised and appropriately anonymised data for demonstrations.

The assignment's `data.csv` should contain at least 20 genuine entries collected by the developer, with a clear explanation of the collection method.

## 10. Security Considerations

The application includes or is intended to include:

- Password hashing using PBKDF2-HMAC-SHA256 with individual salts.
- Role-based access for administrators and employees.
- Parameterised SQL queries.
- Input validation.
- Restricted access to administrative functionality.

Security controls should be tested before production use.

## 11. Current Limitations

- Call classification is rule-based and may not recognise every possible customer remark.
- Unknown or ambiguous remarks require manual review.
- Analytics depend on the quality and completeness of imported data.
- SQLite is appropriate for a small prototype, but a larger multi-user deployment may require a more scalable database.
- The application's effectiveness requires validation through actual user feedback.
- This project is a prototype and has not been established as a production deployment for the entire organisation.

## 12. Project Demonstration

A working application demonstration video is included in the repository under the `video/` folder.

The recording provides a visual walkthrough of the application's functionality and demonstrates its main workflows.

**[View Application Demonstration Videos](video/)**

The demonstration covers the following application workflows:

- Application startup and login.
- Administrator authentication.
- Employee account management.
- Employee login and call logging.
- Calling analytics and employee activity.
- Separate customer onboarding analytics.
- Employee target assignment and progress monitoring.

The video folder contains the recorded demonstration of the implemented application.

## 13. Assignment Research and Evidence

The project documentation includes:

| File              | Purpose                                           |
| ----------------- | ------------------------------------------------- |
| `research.md`   | Problem analysis and existing solution research   |
| `fieldwork.md`  | Workplace observation and interview documentation |
| `data.csv`      | Self-collected raw data                           |
| `reflection.md` | Personal development reflection                   |
| `ai-chats/`     | Actual AI conversations used during development   |
| `video/`        | Working application demonstration recordings      |

All fieldwork, data and test claims should reflect work actually completed.

## 14. Future Improvements

Possible future enhancements include:

- Advanced call classification.
- Improved follow-up reminders.
- More detailed employee performance reporting.
- Enhanced data validation and duplicate detection.
- Role-specific dashboards.
- More scalable database architecture.
- Improved audit logging.

## 15. Author

**Project:** OnboardTrack – Employee Call Activity & Customer Onboarding Analytics

**Developer:** Purva Jage

**Technologies:** Python, Streamlit, SQLite, Pandas, Plotly and Pytest.

---

*Built as a practical software engineering project to explore how a focused application can improve employee calling activity management and customer onboarding visibility.*
