"""Base agent class for the hierarchical system."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Sequence

from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage
from langchain_core.tools import BaseTool
from langchain_ollama import ChatOllama

from ..config import get_config
from ..utils import get_logger


class BaseAgent(ABC):
    """Abstract base class for all agents in the system.

    Provides common functionality for LLM interaction, tool binding,
    and message handling.
    """

    def __init__(
        self,
        name: str,
        system_prompt: str,
        tools: Optional[List[BaseTool]] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ):
        """Initialize the base agent.

        Args:
            name: Unique identifier for the agent.
            system_prompt: System prompt defining agent behavior.
            tools: Optional list of tools available to the agent.
            model: Optional model override (uses config default if not provided).
            temperature: Optional temperature override.
        """
        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools or []
        self.logger = get_logger(f"agent.{name}")

        # Get configuration
        config = get_config()
        self.model_name = model or config.ollama.model
        self.temperature = temperature if temperature is not None else config.ollama.temperature

        # Initialize LLM
        self._llm = self._create_llm()

        self.logger.info(
            "agent_initialized",
            name=name,
            model=self.model_name,
            num_tools=len(self.tools),
        )

    def _create_llm(self) -> ChatOllama:
        """Create the LLM instance with optional tool binding."""
        config = get_config()

        llm = ChatOllama(
            base_url=config.ollama.base_url,
            model=self.model_name,
            temperature=self.temperature,
        )

        # Bind tools if available
        if self.tools:
            llm = llm.bind_tools(self.tools)

        return llm

    @property
    def llm(self) -> ChatOllama:
        """Get the LLM instance."""
        return self._llm

    def create_messages(
        self,
        user_message: str,
        history: Optional[List[BaseMessage]] = None,
    ) -> List[BaseMessage]:
        """Create a message list with system prompt, history, and user message.

        Args:
            user_message: The current user/task message.
            history: Optional conversation history.

        Returns:
            List of messages ready for LLM invocation.
        """
        messages = [SystemMessage(content=self.system_prompt)]

        if history:
            messages.extend(history)

        messages.append(HumanMessage(content=user_message))

        return messages

    def invoke(
        self,
        message: str,
        history: Optional[List[BaseMessage]] = None,
    ) -> AIMessage:
        """Invoke the agent with a message.

        Args:
            message: The message/task for the agent.
            history: Optional conversation history.

        Returns:
            AI response message.
        """
        self.logger.info("agent_invoke_started", message_length=len(message))

        messages = self.create_messages(message, history)
        response = self._llm.invoke(messages)

        self.logger.info(
            "agent_invoke_completed",
            response_length=len(response.content) if response.content else 0,
            has_tool_calls=bool(response.tool_calls) if hasattr(response, "tool_calls") else False,
        )

        return response

    async def ainvoke(
        self,
        message: str,
        history: Optional[List[BaseMessage]] = None,
    ) -> AIMessage:
        """Async invoke the agent with a message.

        Args:
            message: The message/task for the agent.
            history: Optional conversation history.

        Returns:
            AI response message.
        """
        self.logger.info("agent_ainvoke_started", message_length=len(message))

        messages = self.create_messages(message, history)
        response = await self._llm.ainvoke(messages)

        self.logger.info(
            "agent_ainvoke_completed",
            response_length=len(response.content) if response.content else 0,
        )

        return response

    @abstractmethod
    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process the current state and return updates.

        This is the main method called by LangGraph nodes.

        Args:
            state: Current graph state.

        Returns:
            State updates to apply.
        """
        pass

    def format_tool_results(self, tool_calls: List[Dict], results: List[str]) -> str:
        """Format tool call results for inclusion in messages.

        Args:
            tool_calls: List of tool call dictionaries.
            results: Corresponding results from tool execution.

        Returns:
            Formatted string of tool results.
        """
        formatted = []
        for call, result in zip(tool_calls, results):
            tool_name = call.get("name", "unknown")
            formatted.append(f"Tool: {tool_name}\nResult: {result}")
        return "\n\n".join(formatted)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}', model='{self.model_name}')"
