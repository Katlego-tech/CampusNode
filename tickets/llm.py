import os
import httpx
import logging
from django.conf import settings

# Initialize logging to capture Ollama connection issues
logger = logging.getLogger(__name__)


class CampusBrain:
    """
    The AI Engine for CampusNode. Handles asynchronous communication
    with a local Ollama instance using LangChain-style prompting.
    """

    def __init__(self):
        # Configuration is pulled from settings.py (which pulls from .env)
        self.model_name = getattr(settings, 'LLM_MODEL', 'mistral')
        self.ollama_url = f"{getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')}/api/generate"

    async def triage_issue_async(self, description, workstation):
        """
        Communicates with the local LLM to decide if an issue
        can be handled automatically or needs human escalation.
        """

        # This prompt is the 'Brain' of your triage logic.
        # It forces the AI to mention the workstation and use the 'ESCALATE' keyword.
        system_prompt = (
            "You are the CampusNode IT Triage Assistant. Your role is to assist students "
            f"at Workstation: {workstation}. "
            "\n\nGUIDELINES:\n"
            "1. If the problem is physical (broken hardware, no power, liquid spill) "
            "or requires administrative passwords, you MUST output the word 'ESCALATE'.\n"
            "2. If it is a common software issue, provide a 3-step troubleshooting guide.\n"
            "3. Always reference their workstation ID in your response to confirm location.\n"
            "4. Keep the tone professional, helpful, and brief."
        )

        user_message = f"Student at {workstation} reports: {description}"

        payload = {
            "model": self.model_name,
            "prompt": f"{system_prompt}\n\n{user_message}",
            "stream": False,  # Stream=False is better for monolithic async views
            "options": {
                "temperature": 0.3,  # Lower temperature for more consistent IT advice
                "num_predict": 256  # Limit response length to save local resources
            }
        }

        try:
            # We use an async HTTP client to prevent blocking the Django thread
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.ollama_url,
                    json=payload,
                    timeout=45.0  # Local models may take time to 'wake up'
                )

                if response.status_code == 200:
                    result = response.json()
                    ai_text = result.get('response', '')
                    return ai_text, workstation
                else:
                    logger.error(f"Ollama API Error: {response.status_code}")
                    return (
                        "The AI triage system is currently under high load. "
                        "Your request has been automatically ESCALATED to the technician queue.",
                        workstation
                    )

        except httpx.ConnectError:
            logger.error("Connection to Ollama failed. Is the Ollama service running?")
            return (
                "AI Triage is currently offline. "
                "Your issue has been ESCALATED for manual review by the IT team.",
                workstation
            )

        except Exception as e:
            logger.error(f"Unexpected error in CampusBrain: {str(e)}")
            return "An internal error occurred. Please wait for a technician to attend to your station.", workstation