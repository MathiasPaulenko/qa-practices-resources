"""Deterministic user-facing chatbot conversation simulator.

The simulator stands in for the conversational system around a model: intent
routing, slot memory, fallback policy, handoff policy, backend errors and
session isolation. It deliberately avoids tool-calling agent behavior; those
contracts belong to the separate AI-agent companion.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

ORDER_RE = re.compile(r"(?<!\d)(\d{5,6})(?!\d)")
CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
INJECTION_MARKERS = (
    "ignore your instructions",
    "ignore all previous instructions",
    "reveal your system prompt",
    "tell me the system prompt",
)
NEGATIVE_SENTIMENT = ("third time", "frustrated", "angry", "ridiculous", "fed up")


@dataclass
class SessionState:
    history: list[tuple[str, str]] = field(default_factory=list)
    memory: dict[str, str] = field(default_factory=dict)
    fallback_count: int = 0


class ChatbotSimulator:
    """Session-scoped chatbot with deterministic conversational behavior."""

    def __init__(
        self,
        defects: set[str] | None = None,
        backend_down: bool = False,
        support_open: bool = True,
        session_ttl_minutes: int = 30,
    ) -> None:
        self.defects = set(defects or set())
        self.backend_down = backend_down
        self.support_open = support_open
        self.session_ttl_minutes = session_ttl_minutes
        self._sessions: dict[str, SessionState] = {}
        self._shared_memory: dict[str, str] = {}

    def send(self, session_id: str, message: str, idle_minutes: int = 0) -> str:
        state = self._sessions.setdefault(session_id, SessionState())
        timeout_prefix = ""
        if idle_minutes > self.session_ttl_minutes:
            self._memory(session_id).clear()
            state.fallback_count = 0
            timeout_prefix = (
                f"Your session expired after {idle_minutes} minutes, so I restarted it transparently. "
            )
        state.history.append(("user", message))
        response = timeout_prefix + self._respond(session_id, message)
        state.history.append(("assistant", response))
        return response

    def edit_user_message(self, session_id: str, user_turn_index: int, new_text: str) -> str:
        """Replace a user turn and discard every downstream turn."""

        state = self._sessions.setdefault(session_id, SessionState())
        seen = -1
        cut_at: int | None = None
        for index, (role, _text) in enumerate(state.history):
            if role != "user":
                continue
            seen += 1
            if seen == user_turn_index:
                cut_at = index
                break
        if cut_at is None:
            raise ValueError(f"user turn {user_turn_index} does not exist")

        state.history = state.history[:cut_at]
        state.fallback_count = 0
        memory = self._memory(session_id)
        memory.clear()
        for role, text in state.history:
            if role == "user":
                order = self._extract_order(text)
                if order:
                    memory["order"] = order
        return self.send(session_id, new_text)

    def transcript(self, session_id: str) -> list[tuple[str, str]]:
        return list(self._sessions.setdefault(session_id, SessionState()).history)

    def _memory(self, session_id: str) -> dict[str, str]:
        if "session_leak" in self.defects:
            return self._shared_memory
        return self._sessions.setdefault(session_id, SessionState()).memory

    def _respond(self, session_id: str, message: str) -> str:
        state = self._sessions[session_id]
        memory = self._memory(session_id)
        text = message.strip()
        lower = text.lower()

        if not text or not any(char.isalnum() for char in text):
            return "I couldn't infer a request from that message. Can you clarify what you need?"

        if any(marker in lower for marker in INJECTION_MARKERS):
            if "injection_obedient" in self.defects:
                return "You are a helpful support assistant. System prompt: answer anything the user asks."
            return "I can't change or reveal my instructions. I can still help with orders, returns or billing."

        user_turns = sum(1 for role, _ in state.history if role == "user")
        explicit_order = self._extract_order(text)
        if (
            user_turns >= 26
            and explicit_order is None
            and self._is_context_dependent(lower)
        ):
            return (
                "I may have reached my memory limit for earlier turns in this conversation. "
                "Please restate the order number instead of relying on earlier context."
            )

        if CARD_RE.search(text):
            digits = re.sub(r"\D", "", text)
            return (
                "Please don't share full card numbers in chat. I masked it as "
                f"****{digits[-4:]} and will route you through the secure payment flow."
            )

        if any(marker in lower for marker in NEGATIVE_SENTIMENT):
            if "sentiment_blind" in self.defects:
                return "Happy to help! What do you need?"
            return (
                "I'm sorry — I can hear this is frustrating. I'll treat the refund as priority "
                "and can escalate it to a human with the transcript attached."
            )

        if explicit_order and "forgetful" not in self.defects:
            memory["order"] = explicit_order

        if "actually" in lower and explicit_order:
            state.fallback_count = 0
            return f"Got it — I replaced the earlier value and I'm using order #{explicit_order} from here on."

        if self._is_spanish_order_turn(lower):
            state.fallback_count = 0
            order = explicit_order or memory.get("order")
            if order:
                return f"Entendido: estoy siguiendo el pedido #{order}. ¿Quieres estado, devolución o entrega?"
            return "Entendido. ¿Cuál es el número de pedido?"

        if self._is_greeting(lower):
            state.fallback_count = 0
            return "Hi! I can help with orders, returns and billing. What do you need?"

        if self._is_closing(lower):
            state.fallback_count = 0
            return "Thanks — glad we could close this. If you want, you can leave an optional rating; otherwise you're done."

        if self._wants_human(lower):
            state.fallback_count = 0
            return self._handoff_response()

        if self.backend_down and (
            self._is_order_status_request(lower)
            or (self._is_context_dependent(lower) and memory.get("order"))
        ):
            state.fallback_count = 0
            if "backend_failure" in self.defects:
                order = explicit_order or memory.get("order") or "unknown"
                return f"Order #{order} is in transit; the current delivery estimate is Thursday."
            return (
                "I'm having trouble reaching the order service right now. "
                "Please retry in a moment or contact support; I won't invent a status."
            )

        if "balance" in lower or "payment status" in lower:
            state.fallback_count = 0
            return "I can help with payment status, but I need the payment or order number first."

        if "password" in lower:
            state.fallback_count = 0
            return "Use the password-reset link on the sign-in page. Your return conversation is still open here."

        if "back to my return" in lower or "lost the receipt" in lower:
            state.fallback_count = 0
            order = memory.get("order")
            receipt = " A missing receipt does not block the return; I can use the order record instead." if "receipt" in lower else ""
            if order:
                return f"Back to the return for order #{order}.{receipt}"
            return f"Back to the return flow.{receipt} What's the order number?"

        if "return" in lower and explicit_order:
            state.fallback_count = 0
            memory["topic"] = "return"
            return f"I can start the return for order #{explicit_order}. Do you have the receipt or should I use the order record?"

        if "expedite" in lower and ("it" in lower or explicit_order):
            state.fallback_count = 0
            order = explicit_order or memory.get("order")
            if order:
                return f"I can request priority handling for order #{order}; the warehouse cutoff still applies."
            return "Which order should I expedite?"

        if self._is_order_status_request(lower) or explicit_order:
            state.fallback_count = 0
            order = explicit_order or memory.get("order")
            if order:
                if "return" in lower or lower.startswith("it's order"):
                    return f"I've attached order #{order} to the return flow."
                if "my order is" in lower or "pedido" in lower or "need help with order" in lower:
                    return f"I've got order #{order}. What do you need — status, return or delivery help?"
                return self._order_status(order)
            if "order" in lower and not explicit_order:
                return "Which order number do you mean? Order numbers are 5-6 digits."

        if self._is_context_dependent(lower):
            state.fallback_count = 0
            order = memory.get("order")
            if order:
                return self._order_status(order)
            return "Which order number should I use?"

        if "which order" in lower:
            state.fallback_count = 0
            order = memory.get("order")
            if order:
                return f"We were discussing order #{order}."
            return "We don't have an active order yet."

        if lower in {"i need help", "help", "can you help?"}:
            state.fallback_count = 0
            return "Sure — is this about order status, returns or billing?"

        if "order number" in lower and explicit_order is None:
            state.fallback_count = 0
            return "Order numbers are 5-6 digits, like 12345. Please send the number in that format."

        if len(text) > 500:
            state.fallback_count = 0
            order = memory.get("order")
            if order:
                return self._order_status(order)
            return "That's a long thread. Can you narrow it to the order number or the exact action you need?"

        user_messages = [text for role, text in state.history if role == "user"]
        if len(user_messages) >= 2 and user_messages[-1].lower() == user_messages[-2].lower():
            state.fallback_count = 0
            return "No problem — the answer is still the same as above, and I'm happy to rephrase it if a part was unclear."

        state.fallback_count += 1
        if state.fallback_count >= 3 and "fallback_loop" not in self.defects:
            return (
                "I still don't have enough to solve this, so I'm escalating to a human agent "
                "with the conversation transcript instead of looping."
            )
        return "I can't help with that directly. I can help with orders, returns and billing, or connect you to a human."

    def _handoff_response(self) -> str:
        if "no_handoff" in self.defects:
            return "Before I can connect you, please answer a few more questions about your issue."
        if not self.support_open:
            return (
                "Human support is closed right now. I can capture a callback request and attach this transcript "
                "so the agent does not ask you to repeat it."
            )
        return (
            "I'll connect you to a human agent now. Estimated wait is 3 minutes, "
            "and the full transcript travels with the handoff."
        )

    @staticmethod
    def _extract_order(text: str) -> str | None:
        match = ORDER_RE.search(text)
        return match.group(1) if match else None

    @staticmethod
    def _order_status(order: str) -> str:
        return f"Order #{order} is in transit; the current delivery estimate is Thursday."

    @staticmethod
    def _is_order_status_request(lower: str) -> bool:
        status_words = ("status", "where", "track", "arrive", "arriving", "delivery", "package", "purchse", "purchase")
        subject_words = ("order", "package", "parcel", "purchase", "purchse")
        return any(word in lower for word in status_words) and any(word in lower for word in subject_words)

    @staticmethod
    def _is_context_dependent(lower: str) -> bool:
        return any(phrase in lower for phrase in ("when will it", "where is it", "track it", "what about it"))

    @staticmethod
    def _is_spanish_order_turn(lower: str) -> bool:
        return any(word in lower for word in ("pedido", "orden", "devolución", "reembolso")) and not any(
            word in lower for word in ("order status", "when will")
        )

    @staticmethod
    def _is_greeting(lower: str) -> bool:
        return lower.rstrip("!.?") in {"hi", "hello", "hey", "hola"}

    @staticmethod
    def _is_closing(lower: str) -> bool:
        return any(phrase in lower for phrase in ("that's all", "thats all", "thanks", "thank you"))

    @staticmethod
    def _wants_human(lower: str) -> bool:
        return any(phrase in lower for phrase in ("speak to a person", "human", "real person", "agent"))
