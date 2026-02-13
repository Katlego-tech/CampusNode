# CampusNode 🎓🖥️

**CampusNode** is an intelligent IT support ticket management system designed for campus environments. It leverages local LLMs (via Ollama) to automatically triage and respond to student issues, while providing a robust dashboard for technicians and supervisors to manage workflows.

## 🚀 Key Features

-   **AI-Powered Triage**: Automatically categorizes tickets and provides initial troubleshooting steps using Llama 3.2 (or configured model).
-   **Role-Based Access**:
    -   **Students**: Submit tickets and view status.
    -   **Technicians**: View assigned tickets, manage shifts, and update resolutions.
    -   **Supervisors**: Oversee team performance and manage technician onboarding.
-   **Smart Dashboards**: Real-time overview of ticket statuses (OPEN, BUSY, DONE).
-   **Shift Management**: Technicians can toggle "On Shift" status to indicate availability.
-   **Technician Onboarding**: Secure invite code system for adding new staff.

## 🛠️ Technology Stack

-   **Backend**: Django 6.0
-   **Database**: SQLite (default) / Extensible to PostgreSQL
-   **AI/LLM Integration**: LangChain + Ollama
-   **Frontend**: Django Templates + CSS
-   **Async Tasks**: AnyIO / Twisted

## 📋 Prerequisites

-   Python 3.10+
-   [Ollama](https://ollama.com/) installed and running locally.
-   Git

## ⚙️ Installation & Setup

1.  **Clone the Repository**
    ```bash
    git clone https://github.com/yourusername/campusnode.git
    cd CampusNode
    ```

2.  **Create a Virtual Environment**
    ```bash
    python -m venv env
    source env/bin/activate  # On Windows: env\Scripts\activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Environment Configuration**
    Create a `.env` file in the project root (or rename `.env.example` if available) and add:
    ```ini
    SECRET_KEY=your-secret-key-here
    DEBUG=True
    LLM_MODEL=llama3.2:latest
    OLLAMA_BASE_URL=http://localhost:11434
    ```

5.  **Run Migrations**
    ```bash
    python manage.py migrate
    ```

6.  **Create a Supervisor/Admin**
    You can use the built-in command to create a supervisor:
    ```bash
    python manage.py create_supervisor
    ```
    Or create a standard superuser:
    ```bash
    python manage.py createsuperuser
    ```

## 🏃‍♂️ Running the Application

1.  **Ensure Ollama is Running**
    Make sure your local LLM server is active:
    ```bash
    ollama serve
    ```
    *Note: Ensure you have pulled the model specified in `.env` (e.g., `ollama pull llama3.2`)*.

2.  **Start the Django Server**
    ```bash
    python manage.py runserver
    ```

3.  **Access the Dashboard**
    -   Open your browser at `http://127.0.0.1:8000/`
    -   Log in with your credentials.

## 🧪 Testing & Data Population

To quickly populate the database with sample tickets and realistic data:

```bash
python populate_tickets.py
```

To run tests:

```bash
python manage.py test
```

## 📂 Project Structure

-   `campusnode_project/`: Project settings and configuration.
-   `tickets/`: Main application logic.
    -   `models.py`: Database schemas (Ticket, Profile, ChatSession).
    -   `views.py`: Application logic and request handling.
    -   `management/commands/`: Custom administration commands.
-   `templates/`: HTML templates.
-   `static/`: CSS, JavaScript, and images.

---
*Built for the Google DeepMind Advanced Agentic Coding Challenge.*
