# Blockchain-Based Blue Carbon Registry and MRV System

## Overview
This is an academic prototype of a software-based registry for Blue Carbon projects. It allows for the registration of ecosystem projects (Mangroves, Seagrass), calculates their carbon sequestration potential using scientific formulas (MRV), and records verified projects onto a simulated private blockchain to ensure data immutability.

## Features
1.  **Project Registration**: Register new blue carbon projects with details like ecosystem type, area, and location.
2.  **MRV System**: Automatically calculates carbon sequestration based on area and ecosystem type.
    *   Mangrove: 6 tons CO₂ / hectare / year
    *   Seagrass: 3 tons CO₂ / hectare / year
3.  **Verification**: Manual verification step to approve projects.
4.  **Blockchain Ledger**: Verified projects are added to a simulated SHA-256 blockchain ledger.
5.  **Dashboard**: View statistics, recent projects, and issued carbon credits.

## Technology Stack
*   **Backend**: Python (Flask)
*   **Database**: SQLite (SQLAlchemy)
*   **Frontend**: HTML, CSS, Jinja2 Templates
*   **Blockchain**: Python `hashlib` (SHA-256)

## Project Structure
```
/project-root
  ├── app.py                # Main Flask application and logic
  ├── database.db           # SQLite database (created on first run)
  ├── templates/            # HTML Templates
  │     ├── index.html
  │     ├── add_project.html
  │     ├── verify.html
  │     └── ledger.html
  ├── static/
  │     └── style.css       # CSS Styles
  └── README.md             # This file
```

## How to Run
1.  **Prerequisites**: Ensure you have Python installed.
2.  **Install Dependencies**:
    ```bash
    pip install flask flask-sqlalchemy
    ```
3.  **Run the Application**:
    Navigate to the `project-root` directory and run:
    ```bash
    python app.py
    ```
4.  **Access the App**:
    Open your web browser and go to `http://127.0.0.1:5000/`

## Workflow
1.  **Register**: Go to "Register Project" and enter project details.
2.  **View Pending**: The project will appear on the Dashboard as "PENDING".
3.  **Verify**: Go to "Verify Projects" and click the "Verify & Mint" button.
4.  **Ledger**: The project is now "VERIFIED". A new block is added to the "Blockchain Ledger" with a unique hash linking to the previous block.
5.  **Credits**: Carbon credits are issued and displayed on the Dashboard.

## Dataset Note
This project uses a simulated approach where data is entered via the form. If a dummy Excel dataset was provided, it can be manually entered or a script can be written to bulk-load it using the `Project` model in `app.py`.

## Academic Constraints
*   No real cryptocurrency or external blockchain network (e.g., Ethereum) is used.
*   No machine learning models are involved; calculations are deterministic based on scientific constants.
