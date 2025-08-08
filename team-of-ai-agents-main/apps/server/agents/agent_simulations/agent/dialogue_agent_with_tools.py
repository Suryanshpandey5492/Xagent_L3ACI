from typing import List, Optional

from mlflow import llm

from langchain.agents import AgentType, initialize_agent
from langchain.schema import AIMessage, SystemMessage
from langchain_community.chat_models import ChatOpenAI

from agents.agent_simulations.agent.dialogue_agent import DialogueAgent
from agents.conversational.output_parser import ConvoOutputParser
from config import Config
from memory.zep.zep_memory import ZepMemory
from services.run_log import RunLogsManager
from typings.agent import AgentWithConfigsOutput
from utils.xagent_wrapper import run_xagent 

class DialogueAgentWithTools(DialogueAgent):
    def __init__(
        self,
        name: str,
        agent_with_configs: AgentWithConfigsOutput,
        system_message: SystemMessage,
        model: ChatOpenAI,
        tools: List[any],
        session_id: str,
        sender_name: str,
        is_memory: bool = False,
        run_logs_manager: Optional[RunLogsManager] = None,
        **tool_kwargs,
    ) -> None:
        super().__init__(name, agent_with_configs, system_message, model)
        self.tools = tools
        self.session_id = session_id
        self.sender_name = sender_name
        self.is_memory = is_memory
        self.run_logs_manager = run_logs_manager

    def send(self) -> str:
        """
        Applies the chatmodel to the message history
        and returns the message string (using XAgent with memory support).
        """
        try:
            # Initialize memory if enabled
            memory = None
            chat_history = []

            if self.is_memory:
                memory = ZepMemory(
                    session_id=self.session_id,
                    url=Config.ZEP_API_URL,
                    api_key=Config.ZEP_API_KEY,
                    memory_key="chat_history",
                    return_messages=True,
                )
                memory.human_name = self.sender_name
                memory.ai_name = self.agent_with_configs.agent.name
                memory.auto_save = False  # we’ll save manually
                chat_history = memory.load_memory_variables({}).get("chat_history", [])

            # Merge stored history with the current message history
            history_text = "\n".join(
                f"{msg.type.capitalize()}: {msg.content}" for msg in chat_history
            )

            # Build contextual prompt
            prompt_parts = []
            if self.system_message:
                prompt_parts.append(self.system_message.content)
            if history_text:
                prompt_parts.append(history_text)
            prompt_parts.extend(self.message_history)
            prompt_parts.append(self.prefix)  # usually the latest user message
            contextual_prompt = "\n".join(prompt_parts)

            # Run with XAgent
            res = run_xagent(contextual_prompt).strip()

            # Save the new interaction if memory is enabled
            if memory:
                memory.save_context(
                    {"input": self.prefix, "chat_history": chat_history},
                    {"output": res},
                )

            return AIMessage(content=res).content

        except Exception as e:
            return f"[XAgent Error] {str(e)}"
