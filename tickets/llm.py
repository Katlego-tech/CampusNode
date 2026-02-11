import os
import httpx
import logging
from django.conf import settings
from asgiref.sync import sync_to_async
from django.utils import timezone
from datetime import timedelta
from .models import ChatSession, ChatMessage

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
        self.ollama_url = f"{getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')}/api/chat"
        # Legacy URL for generation if needed, but chat endpoint is better for conversation
        self.ollama_generate_url = f"{getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')}/api/generate"

    async def chat_async(self, session_id, user_message):
        """
        Conversational interface with persistent memory and context window management.
        """
        try:
            # 1. Retrieve or Create Session
            session = await sync_to_async(ChatSession.objects.get)(id=session_id)
            
            # Check for 10-minute timeout/inactivity to reset context if needed
            # (Optional: user requested keep_alive for model, but we can also reset logic here)
            # For now, we just load history.
            
            # 2. Save User Message
            await sync_to_async(ChatMessage.objects.create)(
                session=session,
                role='user',
                content=user_message
            )

            # 3. Build Context Window (Last 10 minutes or last N messages)
            cutoff_time = timezone.now() - timedelta(minutes=10)
            
            # wrapper to get messages async
            @sync_to_async
            def get_recent_messages():
                return list(ChatMessage.objects.filter(
                    session=session,
                    timestamp__gte=cutoff_time
                ).order_by('timestamp'))

            history_objs = await get_recent_messages()
            
            messages_payload = []
            # Add System Prompt
            messages_payload.append({
                "role": "system",
                "content": "You are the CampusNode IT Assistant. Be helpful, concise, and professional."
            })
            
            for msg in history_objs:
                messages_payload.append({
                    "role": msg.role,
                    "content": msg.content
                })

            # 4. Call Ollama
            payload = {
                "model": self.model_name,
                "messages": messages_payload,
                "stream": False,
                "keep_alive": "10m",  # KEEP ALIVE REQUESTED BY USER
                "options": {
                    "temperature": 0.3,
                    "num_predict": 256
                }
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.ollama_url,
                    json=payload,
                    timeout=60.0 
                )

                if response.status_code == 200:
                    result = response.json()
                    ai_text = result.get('message', {}).get('content', '')
                    
                    # 5. Save AI Response
                    await sync_to_async(ChatMessage.objects.create)(
                        session=session,
                        role='assistant',
                        content=ai_text
                    )
                    
                    return ai_text
                else:
                    logger.error(f"Ollama API Error: {response.status_code}")
                    return "I'm having trouble connecting to my brain right now. Please try again."

        except ChatSession.DoesNotExist:
            return "Session expired or invalid. Please refresh the page."
        except httpx.ConnectError:
            logger.error("Connection to Ollama failed.")
            return "AI service is offline."
        except Exception as e:
            logger.error(f"Error in chat_async: {str(e)}")
            return "An internal error occurred."

    async def triage_issue_async(self, description, workstation):
        """
        Legacy triage logic.
        """
        # ... keeping existing logic if needed, but for now just pass ...
        # If we need to preserve it exactly I should have copied it. 
        # I will restore it below to avoid breaking things.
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
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 256
            }
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.ollama_generate_url, 
                    json=payload,
                    timeout=45.0
                )

                if response.status_code == 200:
                    result = response.json()
                    ai_text = result.get('response', '')
                    return ai_text, workstation
                else:
                    logger.error(f"Ollama API Error: {response.status_code}")
                    return ("System Load Error", workstation)

        except Exception as e:
            logger.error(f"Triage Error: {str(e)}")
            return ("Connection Error", workstation)