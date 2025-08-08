import asyncio

from langchain import hub
from langchain.agents import (AgentExecutor, AgentType, create_react_agent,
                              initialize_agent)
from utils.xagent_wrapper import run_xagent 
from agents.base_agent import BaseAgent
from agents.conversational.output_parser import ConvoOutputParser
from agents.conversational.streaming_aiter import AsyncCallbackHandler
from agents.handle_agent_errors import handle_agent_error
from config import Config
from memory.zep.zep_memory import ZepMemory
from postgres import PostgresChatMessageHistory
from services.pubsub import ChatPubSubService
from services.run_log import RunLogsManager
from services.voice import speech_to_text, text_to_speech
from typings.agent import AgentWithConfigsOutput
from typings.config import AccountSettings, AccountVoiceSettings
from utils.model import get_llm
from utils.system_message import SystemMessageBuilder


class ConversationalAgent(BaseAgent):
    async def run(
        self,
        settings: AccountSettings,
        voice_settings: AccountVoiceSettings,
        chat_pubsub_service: ChatPubSubService,
        agent_with_configs: AgentWithConfigsOutput,
        tools,
        prompt: str,
        voice_url: str,
        history: PostgresChatMessageHistory,
        human_message_id: str,
        run_logs_manager: RunLogsManager,
        pre_retrieved_context: str,
    ):
        # Initialize conversational memory
        memory = ZepMemory(
            session_id=str(self.session_id),
            url=Config.ZEP_API_URL,
            api_key=Config.ZEP_API_KEY,
            memory_key="chat_history",
            return_messages=True,
        )
        memory.human_name = self.sender_name
        memory.ai_name = agent_with_configs.agent.name

        # Build system prompt
        system_message = SystemMessageBuilder(
            agent_with_configs, pre_retrieved_context
        ).build()

        res: str
        try:
            # Load existing memory context for continuity
            memory_vars = memory.load_memory_variables({})
            chat_history = memory_vars.get("chat_history", [])

            # If voice input, transcribe it to text
            if voice_url:
                configs = agent_with_configs.configs
                prompt = speech_to_text(voice_url, configs, voice_settings)

            # Append chat history to the current prompt for context
            contextual_prompt = self._build_contextual_prompt(chat_history, prompt, system_message)

            # Send contextual prompt to XAgent and get the response
            xagent_output = run_xagent(contextual_prompt)
            res = xagent_output.strip()

            # Save both user and AI messages to memory
            memory.save_context(
                {"input": prompt, "chat_history": chat_history},
                {"output": res},
            )

            # Optional: simulate streaming output
            for line in res.splitlines():
                yield line + "\n"

        except Exception as err:
            res = handle_agent_error(err)
            # Save failed attempt as well to maintain continuity
            memory.save_context(
                {"input": prompt, "chat_history": memory.load_memory_variables({})["chat_history"]},
                {"output": res},
            )
            yield res

    def _build_contextual_prompt(self, chat_history, current_prompt, system_message):
        """
        Combines the system message, chat history, and new prompt
        to create a single contextual prompt for better memory retention.
        """
        history_text = "\n".join(
            f"{msg.type.capitalize()}: {msg.content}" for msg in chat_history
        )
        return f"{system_message}\n\n{history_text}\nHuman: {current_prompt}\nAI:"
